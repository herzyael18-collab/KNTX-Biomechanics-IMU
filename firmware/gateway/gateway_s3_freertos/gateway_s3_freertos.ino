/**
 * @file gateway_s3_freertos.ino
 * @brief Firmware del Gateway Central (Espalda Baja) - Proyecto KNTX (Versión PC5 — 4 Nodos)
 * @hardware ESP32-S3-WROOM-1 N16R8 + Bosch GY-BMI160 local por SPI 3 MHz (Segmento Lumbar L4-L5)
 * @author Yael Alejandro Yah Hernández (Firmware Gateway FreeRTOS / SPI / ESP-NOW / BLE / CSV)
 *
 * Arquitectura Dual-Core FreeRTOS (fiel a PC3 Tabla 10 y Figura 7):
 *  - Núcleo 0 (Radio y Sincronización):
 *      * Callback ESP-NOW: copia paquete a `g_rxQueue` (1,000 espacios) sin bloqueo
 *        y dispara pulso PIN_RX_LAT_TRIG (GPIO 4) para osciloscopio (PV-04).
 *      * taskSyncBroadcast (Prioridad 3): emite broadcast SNTP cada 1,000 ms (jitter < 5 ms).
 *      * taskRxConsumer (Prioridad 4): consume `g_rxQueue`, valida Node_ID (1=Tibia, 2=Fémur, 3=Pie),
 *        evalúa jitter, detecta impactos tibiales (> 3.0 g) y encola hacia CSV.
 *  - Núcleo 1 (IMU Lumbar SPI 3 MHz, Cinemática, BLE y Exportación CSV):
 *      * taskMatrixAndOutput (Prioridad 3, 100 Hz exactos):
 *          - Lee el Bosch BMI160 lumbar por FSPI nativo a 3 MHz (SCK=12, MISO=13, MOSI=11, CS=10)
 *            y ejecuta Madgwick 6-DOF (Node_ID = 0).
 *          - Aplica Failsafe (350 ms) sin bloquear la cola ni BLE.
 *          - Calcula cuaternión relativo sin Gimbal Lock de Rodilla (Fémur-Tibia) y Tobillo (Tibia-Pie).
 *          - Emite notificaciones BLE 5.0 y CSV estándar RF-08 a 921,600 baudios.
 *
 * Conexión Bosch GY-BMI160 local en ESP32-S3 (FSPI nativo):
 *   - 3V3     -> VIN (o VCC)
 *   - GND     -> GND
 *   - GPIO 12 -> SCL (SCK)
 *   - GPIO 13 -> SA0 (MISO / SDO)
 *   - GPIO 11 -> SDA (MOSI / SDI)
 *   - GPIO 10 -> CS  (CSB)
 *
 * Comandos por Monitor Serie (921,600 baudios):
 *   'c' -> Captura postura neutral (tara q_calib para calibración sensor-segmento RF-03)
 *   'r' -> Alterna salida CSV crudo (RF-08)
 *   'x' / 'y' / 'z' -> Selecciona eje articular principal para descomposición Twist
 *   'g' -> Imprime diagnóstico inmediato de salud
 */

#include <Arduino.h>
#include <SPI.h>
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include <esp_system.h>
#include <BLE.h>
#include <math.h>
#include "../../common/kntx_protocol.h"

// ============================================================================
// CONFIGURACIÓN DE HARDWARE Y CONSTANTES DEL SISTEMA
// ============================================================================
#define PIN_RX_LAT_TRIG   4    // Pulso de recepción ESP-NOW para osciloscopio (PV-04)

// Pines FSPI nativos de ESP32-S3 para Bosch GY-BMI160 Lumbar (Node_ID = 0)
#define PIN_LUMBAR_CS     10
#define PIN_LUMBAR_MOSI   11
#define PIN_LUMBAR_SCK    12
#define PIN_LUMBAR_MISO   13
#define LUMBAR_SPI_HZ     3000000UL

#define MAX_NODES         13   // Índices 0..12
#define RX_QUEUE_LEN      1000 // 1,000 paquetes en RAM -> 0 overflows a 1,200 pkt/s
#define CSV_QUEUE_LEN     512  // Soporta holgadamente 4 nodos x 100 Hz = 400 filas/s
#define WINDOW_MS         10   // Ventana de ensamblado de matriz cinemática (100 Hz)
#define NODE_TIMEOUT_MS   500  // Timeout Failsafe (<= 500 ms PC5) sin falsos positivos al caminar
#define SYNC_PERIOD_MS    1000 // Broadcast SNTP cada 1,000 ms (RP-01)
#define IMPACT_THRESH_G   3.0f // Umbral de contacto inicial (foot strike, RF-05)
#define MADGWICK_BETA     0.10f

// Registros Bosch BMI160 (Lumbar local)
#define BMI160_REG_CHIP_ID      0x00
#define BMI160_REG_PMU_STATUS   0x03
#define BMI160_REG_DATA_GYR_X_L 0x0C
#define BMI160_REG_ACC_CONF     0x40
#define BMI160_REG_ACC_RANGE    0x41
#define BMI160_REG_GYR_CONF     0x42
#define BMI160_REG_GYR_RANGE    0x43
#define BMI160_REG_CMD          0x7E
#define BMI160_REG_SPI_WAKE     0x7F

static const float ACC_LSB_TO_G    = 16.0f / 32768.0f;
static const float GYR_LSB_TO_RADS = (2000.0f / 32768.0f) * (PI / 180.0f);
static SPISettings g_lumbarSpiSettings(LUMBAR_SPI_HZ, MSBFIRST, SPI_MODE0);

// UUIDs del Servicio BLE KNTX (API BLE ESP32 Core 4.x)
static const BLEUUID KNTX_BLE_SVC_UUID("12345678-1234-5678-1234-56789abcdef0");
static const BLEUUID KNTX_BLE_CHR_UUID("12345678-1234-5678-1234-56789abcdef1");
static const BLEUUID KNTX_BLE_CMD_UUID("12345678-1234-5678-1234-56789abcdef2");

// ============================================================================
// ESTRUCTURAS DE ESTADO DE VENTANA Y TELEMETRÍA
// ============================================================================
typedef struct {
  bool          presentInWindow;
  bool          online;
  uint32_t      lastGatewayRxMs;
  uint32_t      lastTimestampMs;
  uint16_t      lastSeq;
  uint32_t      rxPackets;
  uint32_t      lostPackets;
  kntx_packet_t data;
  kntx_quat_t   qCalibConj;   // Conjugado de postura neutral (tara sensor-segmento)
  float         eUp[3];       // Vector gravedad unitario en N-Pose (Seel 2014, inmune a deriva yaw)
  float         eFwd[3];      // Vector sagital perpendicular a eUp (CCW positivo)
  float         uHinge[3];    // Eje de bisagra mediolateral del segmento en marco local del sensor
  bool          sagittalReady;
  // Acumuladores temporales para calibración funcional ('f': 1 flexión de rodilla / sentadilla)
  float         funcPeakDeg;
  float         funcPeakG[3];
  float         lastThetaDeg;
  uint32_t      prevSecPkts;
  uint16_t      measuredHz;
} node_state_t;

static node_state_t g_nodes[MAX_NODES];

// Detector de pasos 100 Hz (marcha + carrera) y peak-hold de impacto para BLE 50 Hz
static volatile float    g_bleWindowMaxTibiaG = 1.0f;
static volatile uint32_t g_stepCount          = 0;
static uint32_t          g_lastStepMs         = 0;
static uint32_t          g_lastImpact3gMs     = 0;
static float             g_dynBaseG           = 1.0f;
static volatile float    g_swingMinDeg        = 0.0f;
static volatile float    g_swingMaxDeg        = 0.0f;

static inline float adaptiveMadgwickBeta(float ax, float ay, float az) {
  float aMag = sqrtf(ax * ax + ay * ay + az * az);
  float dev = fabsf(aMag - 1.0f);
  if (dev <= 0.12f) return 0.05f;
  if (dev >= 0.45f) return 0.002f;
  return 0.05f - ((dev - 0.12f) / 0.33f) * 0.048f;
}
static volatile bool     g_funcCalibActive = false;
static volatile uint32_t g_funcCalibEndMs  = 0;

// Recursos FreeRTOS (Dual-Core: Core 0 Radio/Bluedroid + Core 1 IMU/Cinemática)
typedef struct {
  uint8_t len;
  char    buf[115];
} ble_tx_frame_t;

static QueueHandle_t     g_rxQueue      = NULL;
static QueueHandle_t     g_csvQueue     = NULL;
static QueueHandle_t     g_bleTxMailbox = NULL; // Mailbox de 1 slot (xQueueOverwrite) Core 1 -> Core 0
static SemaphoreHandle_t g_matrixMutex  = NULL;

// BLE (gestionado íntegramente en Core 0 junto a BTC_TASK para cero contención entre núcleos)
static BLEServer         g_bleServer;
static BLECharacteristic g_bleCharTx;
static BLECharacteristic g_bleCharRx;
static volatile bool     g_bleConnected      = false;
static volatile bool     g_bleSubscribed     = false;
static volatile uint32_t g_bleConnectMs      = 0;
static volatile char     g_bleCmdPending     = 0;
static volatile uint32_t g_bleRestartAdvAtMs = 0;

// Estado IMU Lumbar local (Bosch BMI160 por SPI 3 MHz + auto-recuperación)
static bool     g_hasLocalBmi      = false;
static uint8_t  g_lumbarChipId     = 0x00;
static uint8_t  g_lumBadStreak     = 0;
static uint32_t g_lumRecoverCount  = 0;
static float    g_lumQ[4]          = {1.0f, 0.0f, 0.0f, 0.0f};
static float    g_lumBias[3]       = {0.0f, 0.0f, 0.0f};
static uint16_t g_lumSeq           = 0;
static uint32_t g_lumLastSpiUs     = 0;
static uint64_t g_lumLastSampleUs  = 0;
static volatile bool g_pendingCalibAll = false;
static volatile uint32_t g_calibTareAtMs = 0;

// Contadores globales de salud y métricas
static volatile uint32_t  g_queueOverflows = 0;
static volatile uint32_t  g_totalRxPkts    = 0;
static volatile uint32_t  g_jitterExceeds  = 0;
static volatile int32_t   g_maxJitterMs    = 0;
static volatile uint32_t  g_impactEvents   = 0;
static volatile bool      g_csvMode        = true;
static int                g_flexAxis       = 2; // 0=X, 1=Y, 2=Z

// ============================================================================
// DRIVER NATIVO SPI 3 MHz + MADGWICK 6-DOF PARA BMI160 LUMBAR LOCAL
// ============================================================================

static uint8_t lumBmiReadReg(uint8_t reg) {
  SPI.beginTransaction(g_lumbarSpiSettings);
  digitalWrite(PIN_LUMBAR_CS, LOW);
  SPI.transfer(reg | 0x80);
  uint8_t val = SPI.transfer(0x00);
  digitalWrite(PIN_LUMBAR_CS, HIGH);
  SPI.endTransaction();
  return val;
}

static void lumBmiWriteReg(uint8_t reg, uint8_t val) {
  SPI.beginTransaction(g_lumbarSpiSettings);
  digitalWrite(PIN_LUMBAR_CS, LOW);
  SPI.transfer(reg & 0x7F);
  SPI.transfer(val);
  digitalWrite(PIN_LUMBAR_CS, HIGH);
  SPI.endTransaction();
}

static void lumBmiReadRaw(int16_t &gx, int16_t &gy, int16_t &gz,
                          int16_t &ax, int16_t &ay, int16_t &az) {
  uint8_t raw[12];
  uint64_t t0 = esp_timer_get_time();
  SPI.beginTransaction(g_lumbarSpiSettings);
  digitalWrite(PIN_LUMBAR_CS, LOW);
  SPI.transfer(BMI160_REG_DATA_GYR_X_L | 0x80);
  for (int i = 0; i < 12; i++) raw[i] = SPI.transfer(0x00);
  digitalWrite(PIN_LUMBAR_CS, HIGH);
  SPI.endTransaction();
  g_lumLastSpiUs = (uint32_t)(esp_timer_get_time() - t0);

  gx = (int16_t)((uint16_t)raw[0]  | ((uint16_t)raw[1]  << 8));
  gy = (int16_t)((uint16_t)raw[2]  | ((uint16_t)raw[3]  << 8));
  gz = (int16_t)((uint16_t)raw[4]  | ((uint16_t)raw[5]  << 8));
  ax = (int16_t)((uint16_t)raw[6]  | ((uint16_t)raw[7]  << 8));
  ay = (int16_t)((uint16_t)raw[8]  | ((uint16_t)raw[9]  << 8));
  az = (int16_t)((uint16_t)raw[10] | ((uint16_t)raw[11] << 8));
}

static void madgwickLumbarUpdate(float gx, float gy, float gz,
                                 float ax, float ay, float az,
                                 float dt, float beta) {
  float q0 = g_lumQ[0], q1 = g_lumQ[1], q2 = g_lumQ[2], q3 = g_lumQ[3];
  float recipNorm, s0, s1, s2, s3;
  float qDot1 = 0.5f * (-q1 * gx - q2 * gy - q3 * gz);
  float qDot2 = 0.5f * ( q0 * gx + q2 * gz - q3 * gy);
  float qDot3 = 0.5f * ( q0 * gy - q1 * gz + q3 * gx);
  float qDot4 = 0.5f * ( q0 * gz + q1 * gy - q2 * gx);

  float aNormSq = ax * ax + ay * ay + az * az;
  if (aNormSq > 1e-6f) {
    recipNorm = 1.0f / sqrtf(aNormSq);
    ax *= recipNorm; ay *= recipNorm; az *= recipNorm;

    float _2q0 = 2.0f * q0, _2q1 = 2.0f * q1, _2q2 = 2.0f * q2, _2q3 = 2.0f * q3;
    float _4q0 = 4.0f * q0, _4q1 = 4.0f * q1, _4q2 = 4.0f * q2;
    float _8q1 = 8.0f * q1, _8q2 = 8.0f * q2;
    float q0q0 = q0 * q0, q1q1 = q1 * q1, q2q2 = q2 * q2, q3q3 = q3 * q3;

    s0 = _4q0 * q2q2 + _2q2 * ax + _4q0 * q1q1 - _2q1 * ay;
    s1 = _4q1 * q3q3 - _2q3 * ax + 4.0f * q0q0 * q1 - _2q0 * ay - _4q1 + _8q1 * q1q1 + _8q1 * q2q2 + _4q1 * az;
    s2 = 4.0f * q0q0 * q2 + _2q0 * ax + _4q2 * q3q3 - _2q3 * ay - _4q2 + _8q2 * q1q1 + _8q2 * q2q2 + _4q2 * az;
    s3 = 4.0f * q1q1 * q3 - _2q1 * ax + 4.0f * q2q2 * q3 - _2q2 * ay;

    float sNormSq = s0 * s0 + s1 * s1 + s2 * s2 + s3 * s3;
    if (sNormSq > 1e-12f) {
      recipNorm = 1.0f / sqrtf(sNormSq);
      qDot1 -= beta * s0 * recipNorm;
      qDot2 -= beta * s1 * recipNorm;
      qDot3 -= beta * s2 * recipNorm;
      qDot4 -= beta * s3 * recipNorm;
    }
  }

  q0 += qDot1 * dt; q1 += qDot2 * dt; q2 += qDot3 * dt; q3 += qDot4 * dt;
  recipNorm = 1.0f / sqrtf(q0 * q0 + q1 * q1 + q2 * q2 + q3 * q3);
  g_lumQ[0] = q0 * recipNorm;
  g_lumQ[1] = q1 * recipNorm;
  g_lumQ[2] = q2 * recipNorm;
  g_lumQ[3] = q3 * recipNorm;
}

static bool initLocalLumbarBmi160() {
  pinMode(PIN_LUMBAR_CS, OUTPUT);
  digitalWrite(PIN_LUMBAR_CS, HIGH);
  SPI.begin(PIN_LUMBAR_SCK, PIN_LUMBAR_MISO, PIN_LUMBAR_MOSI, PIN_LUMBAR_CS);
  delay(20);

  for (int attempt = 0; attempt < 3; attempt++) {
    // Activar SPI (flanco CSB + lectura dummy 0x7F)
    digitalWrite(PIN_LUMBAR_CS, LOW); delayMicroseconds(50); digitalWrite(PIN_LUMBAR_CS, HIGH);
    delay(2);
    (void)lumBmiReadReg(BMI160_REG_SPI_WAKE);
    delay(5);

    // Soft Reset
    lumBmiWriteReg(BMI160_REG_CMD, 0xB6);
    delay(90);

    // Re-activar SPI tras Soft Reset
    digitalWrite(PIN_LUMBAR_CS, LOW); delayMicroseconds(50); digitalWrite(PIN_LUMBAR_CS, HIGH);
    delay(2);
    (void)lumBmiReadReg(BMI160_REG_SPI_WAKE);
    delay(5);

    g_lumbarChipId = lumBmiReadReg(BMI160_REG_CHIP_ID);
    if (g_lumbarChipId == 0xD1) break;
    delay(30);
  }
  if (g_lumbarChipId != 0xD1) {
    Serial.printf("# [INFO] BMI160 Lumbar no detectado al arranque (CHIP_ID=0x%02X); reintentando auto...\n", g_lumbarChipId);
    return false;
  }

  lumBmiWriteReg(BMI160_REG_CMD, 0x11); delay(15);  // Accel Normal
  lumBmiWriteReg(BMI160_REG_CMD, 0x15); delay(100); // Gyro Normal
  lumBmiWriteReg(BMI160_REG_ACC_CONF,  0x29); delay(2); // 200 Hz
  lumBmiWriteReg(BMI160_REG_ACC_RANGE, 0x0C); delay(2); // ±16 g
  lumBmiWriteReg(BMI160_REG_GYR_CONF,  0x29); delay(2); // 200 Hz
  lumBmiWriteReg(BMI160_REG_GYR_RANGE, 0x00); delay(10); // ±2000 °/s

  uint8_t pmu = lumBmiReadReg(BMI160_REG_PMU_STATUS);
  if ((pmu & 0x3C) != 0x14) {
    Serial.printf("# [WARN] BMI160 Lumbar PMU inesperado: 0x%02X\n", pmu);
    return false;
  }

  // Calibración rápida estática (150 muestras = 1.5 s)
  double sGx = 0, sGy = 0, sGz = 0, sAx = 0, sAy = 0, sAz = 0;
  for (int i = 0; i < 150; i++) {
    int16_t gxR, gyR, gzR, axR, ayR, azR;
    lumBmiReadRaw(gxR, gyR, gzR, axR, ayR, azR);
    sGx += (double)gxR * GYR_LSB_TO_RADS;
    sGy += (double)gyR * GYR_LSB_TO_RADS;
    sGz += (double)gzR * GYR_LSB_TO_RADS;
    sAx += (double)axR * ACC_LSB_TO_G;
    sAy += (double)ayR * ACC_LSB_TO_G;
    sAz += (double)azR * ACC_LSB_TO_G;
    delay(10);
  }
  g_lumBias[0] = (float)(sGx / 150.0);
  g_lumBias[1] = (float)(sGy / 150.0);
  g_lumBias[2] = (float)(sGz / 150.0);

  float mAx = (float)(sAx / 150.0), mAy = (float)(sAy / 150.0), mAz = (float)(sAz / 150.0);
  g_lumQ[0] = 1.0f; g_lumQ[1] = 0.0f; g_lumQ[2] = 0.0f; g_lumQ[3] = 0.0f;
  for (int i = 0; i < 150; i++) {
    madgwickLumbarUpdate(0, 0, 0, mAx, mAy, mAz, 0.01f, 1.5f);
  }

  g_lumLastSampleUs = esp_timer_get_time();
  Serial.printf("# [OK] Bosch BMI160 Lumbar detectado en SPI 3 MHz (CHIP_ID=0xD1 | SPI=%lu us | Accel=[%.2f,%.2f,%.2f]g)\n",
                (unsigned long)g_lumLastSpiUs, mAx, mAy, mAz);
  return true;
}

// ============================================================================
// CALLBACKS ESP-NOW (NÚCLEO 0)
// ============================================================================

void onEspNowRecv(const esp_now_recv_info_t *info, const uint8_t *incomingData, int len) {
  (void)info;
  if (len != (int)sizeof(kntx_packet_t)) return;
  if (incomingData[0] != KNTX_MSG_DATA) return;

  digitalWrite(PIN_RX_LAT_TRIG, HIGH);

  kntx_packet_t pkt;
  memcpy(&pkt, incomingData, sizeof(kntx_packet_t));
  if (xQueueSend(g_rxQueue, &pkt, 0) != pdPASS) {
    g_queueOverflows++;
  }

  digitalWrite(PIN_RX_LAT_TRIG, LOW);
}

// ============================================================================
// ÁLGEBRA BIOMECÁNICA: SEEL (2014) SAGITAL SIN DERIVA YAW + GROOD & SUNTAY
// ============================================================================

static inline float vecDot3(const float a[3], const float b[3]) {
  return a[0]*b[0] + a[1]*b[1] + a[2]*b[2];
}

static inline void vecCross3(const float a[3], const float b[3], float out[3]) {
  out[0] = a[1]*b[2] - a[2]*b[1];
  out[1] = a[2]*b[0] - a[0]*b[2];
  out[2] = a[0]*b[1] - a[1]*b[0];
}

static inline bool vecNorm3(float v[3]) {
  float n = sqrtf(v[0]*v[0] + v[1]*v[1] + v[2]*v[2]);
  if (n < 1e-5f) return false;
  v[0] /= n; v[1] /= n; v[2] /= n;
  return true;
}

// Extrae vector gravedad unitario (0,0,1) del mundo expresado en el marco local del sensor: conj(q) * (0,0,1) * q
static inline void quatGravityLocal(const kntx_quat_t &q, float gOut[3]) {
  gOut[0] = 2.0f * (q.x * q.z - q.w * q.y);
  gOut[1] = 2.0f * (q.y * q.z + q.w * q.x);
  gOut[2] = q.w * q.w - q.x * q.x - q.y * q.y + q.z * q.z;
  vecNorm3(gOut);
}

static void initDefaultHingeAxes() {
  // Ejes mediolaterales CCW medidos experimentalmente en cuerpo (N0 Lumbar, N1 Tibia, N2 Fémur, N3 Pie)
  const float defHinge[MAX_NODES][3] = {
    { 0.0f,  0.0f, -1.0f}, // Nodo 0: Lumbar (ESP32-S3 espalda baja)
    { 0.0f,  0.0f, -1.0f}, // Nodo 1: Tibia  (BNO085 lateral derecha)
    { 0.0f,  0.0f, -1.0f}, // Nodo 2: Fémur  (BMI160 lateral derecha)
    {-1.0f,  0.0f,  0.0f}  // Nodo 3: Pie    (BMI160 plano sobre empeine, dorsiflexión +)
  };
  for (int i = 0; i < MAX_NODES; i++) {
    g_nodes[i].uHinge[0] = defHinge[i][0];
    g_nodes[i].uHinge[1] = defHinge[i][1];
    g_nodes[i].uHinge[2] = defHinge[i][2];
    g_nodes[i].eUp[0] = 0.0f; g_nodes[i].eUp[1] = 0.0f; g_nodes[i].eUp[2] = 1.0f;
    g_nodes[i].eFwd[0] = 1.0f; g_nodes[i].eFwd[1] = 0.0f; g_nodes[i].eFwd[2] = 0.0f;
    g_nodes[i].sagittalReady = false;
  }
}

static void buildSagittalBasis(node_state_t &nd) {
  float d = vecDot3(nd.uHinge, nd.eUp);
  float u[3] = { nd.uHinge[0] - d * nd.eUp[0],
                 nd.uHinge[1] - d * nd.eUp[1],
                 nd.uHinge[2] - d * nd.eUp[2] };
  if (!vecNorm3(u)) {
    // Respaldo si el eje por defecto quedó colineal con la gravedad
    float alt[3] = {1.0f, 0.0f, 0.0f};
    if (fabsf(nd.eUp[0]) >= 0.8f) { alt[0] = 0.0f; alt[1] = 1.0f; }
    float d2 = vecDot3(alt, nd.eUp);
    u[0] = alt[0] - d2 * nd.eUp[0];
    u[1] = alt[1] - d2 * nd.eUp[1];
    u[2] = alt[2] - d2 * nd.eUp[2];
    vecNorm3(u);
  }
  vecCross3(u, nd.eUp, nd.eFwd);
  vecNorm3(nd.eFwd);
  nd.sagittalReady = true;
}

static float computeSegmentSagittalDeg(const node_state_t &nd) {
  if (!nd.online || !nd.sagittalReady) return 0.0f;
  kntx_quat_t q = kntx_quat_norm({nd.data.quat[0], nd.data.quat[1], nd.data.quat[2], nd.data.quat[3]});
  float gCur[3];
  quatGravityLocal(q, gCur);
  float sinA = vecDot3(gCur, nd.eFwd);
  float cosA = vecDot3(gCur, nd.eUp);
  return atan2f(sinA, cosA) * (180.0f / (float)M_PI);
}

static void startFunctionalCalib() {
  if (xSemaphoreTake(g_matrixMutex, pdMS_TO_TICKS(50)) == pdTRUE) {
    for (int i = 0; i < MAX_NODES; i++) {
      g_nodes[i].funcPeakDeg = 0.0f;
      g_nodes[i].funcPeakG[0] = g_nodes[i].eUp[0];
      g_nodes[i].funcPeakG[1] = g_nodes[i].eUp[1];
      g_nodes[i].funcPeakG[2] = g_nodes[i].eUp[2];
    }
    xSemaphoreGive(g_matrixMutex);
  }
  g_funcCalibEndMs = millis() + 3500;
  g_funcCalibActive = true;
  Serial.println("# [FUNC-CALIB] Haz 1 flexion de rodilla / sentadilla (3.5 s) para auto-alinear ejes 3D...");
}

float computeJointFlexionDeg(const kntx_quat_t qProx, const kntx_quat_t qDist, kntx_quat_t *qRelOut) {
  kntx_quat_t qRel = kntx_quat_norm(kntx_quat_mul(kntx_quat_conj(qProx), qDist));
  if (qRel.w < 0.0f) {
    qRel.w = -qRel.w; qRel.x = -qRel.x; qRel.y = -qRel.y; qRel.z = -qRel.z;
  }
  if (qRelOut) *qRelOut = qRel;

  float qAxis = (g_flexAxis == 0) ? qRel.x : ((g_flexAxis == 1) ? qRel.y : qRel.z);
  return 2.0f * atan2f(qAxis, qRel.w) * (180.0f / (float)M_PI);
}

static bool lumBmiWakeOnly() {
  digitalWrite(PIN_LUMBAR_CS, LOW); delayMicroseconds(50); digitalWrite(PIN_LUMBAR_CS, HIGH);
  delay(2);
  (void)lumBmiReadReg(BMI160_REG_SPI_WAKE);
  delay(4);
  if (lumBmiReadReg(BMI160_REG_CHIP_ID) != 0xD1) return false;
  lumBmiWriteReg(BMI160_REG_CMD, 0x11); delay(12);
  lumBmiWriteReg(BMI160_REG_CMD, 0x15); delay(85);
  lumBmiWriteReg(BMI160_REG_ACC_CONF,  0x29); delay(2);
  lumBmiWriteReg(BMI160_REG_ACC_RANGE, 0x0C); delay(2);
  lumBmiWriteReg(BMI160_REG_GYR_CONF,  0x29); delay(2);
  lumBmiWriteReg(BMI160_REG_GYR_RANGE, 0x00); delay(5);
  return ((lumBmiReadReg(BMI160_REG_PMU_STATUS) & 0x3C) == 0x14);
}

static void lumBmiCalibrateFast(int nSamples) {
  double sGx = 0, sGy = 0, sGz = 0, sAx = 0, sAy = 0, sAz = 0;
  int valid = 0;
  for (int i = 0; i < nSamples; i++) {
    int16_t gxR, gyR, gzR, axR, ayR, azR;
    lumBmiReadRaw(gxR, gyR, gzR, axR, ayR, azR);
    if (!((axR == -1 && ayR == -1 && azR == -1) || (axR == 0 && ayR == 0 && azR == 0))) {
      sGx += (double)gxR * GYR_LSB_TO_RADS;
      sGy += (double)gyR * GYR_LSB_TO_RADS;
      sGz += (double)gzR * GYR_LSB_TO_RADS;
      sAx += (double)axR * ACC_LSB_TO_G;
      sAy += (double)ayR * ACC_LSB_TO_G;
      sAz += (double)azR * ACC_LSB_TO_G;
      valid++;
    }
    delay(10);
  }
  if (valid >= 20) {
    g_lumBias[0] = (float)(sGx / valid);
    g_lumBias[1] = (float)(sGy / valid);
    g_lumBias[2] = (float)(sGz / valid);
    float mAx = (float)(sAx / valid), mAy = (float)(sAy / valid), mAz = (float)(sAz / valid);
    g_lumQ[0] = 1.0f; g_lumQ[1] = 0.0f; g_lumQ[2] = 0.0f; g_lumQ[3] = 0.0f;
    for (int i = 0; i < 150; i++) madgwickLumbarUpdate(0, 0, 0, mAx, mAy, mAz, 0.01f, 1.5f);
  }
  if (xSemaphoreTake(g_matrixMutex, pdMS_TO_TICKS(10)) == pdTRUE) {
    g_nodes[NODE_ID_LUMBAR].lastGatewayRxMs = millis();
    xSemaphoreGive(g_matrixMutex);
  }
  g_lumLastSampleUs = esp_timer_get_time();
}

static void triggerInBodyCalibration() {
  static uint32_t calibSeq = 90000;
  calibSeq++;
  Serial.println("# [CALIB] Iniciando calibracion completa en postura neutral (1.5 s quieto)...");
  for (int k = 0; k < 3; k++) {
    kntx_sync_t syncMsg;
    syncMsg.msg_type    = KNTX_MSG_SYNC;
    syncMsg.gateway_ms  = millis();
    syncMsg.sync_seq    = calibSeq;
    syncMsg.reset_calib = 1;
    esp_now_send(KNTX_BROADCAST_MAC, (uint8_t *)&syncMsg, sizeof(kntx_sync_t));
    delay(25);
  }
  g_pendingCalibAll = true;
  g_calibTareAtMs = millis() + 1450;
}

void captureNeutralPose() {
  if (xSemaphoreTake(g_matrixMutex, pdMS_TO_TICKS(50)) == pdTRUE) {
    for (int i = 0; i < MAX_NODES; i++) {
      if (g_nodes[i].online) {
        kntx_quat_t q = kntx_quat_norm({
          g_nodes[i].data.quat[0], g_nodes[i].data.quat[1],
          g_nodes[i].data.quat[2], g_nodes[i].data.quat[3]
        });
        g_nodes[i].qCalibConj = kntx_quat_conj(q);
        quatGravityLocal(q, g_nodes[i].eUp);
        buildSagittalBasis(g_nodes[i]);
      }
    }
    xSemaphoreGive(g_matrixMutex);
    Serial.println("# [CALIB] Postura neutral (N-Pose + base sagital sin deriva yaw) capturada.");
  }
}

// ============================================================================
// TAREAS FREERTOS - NÚCLEO 0 (RECEPCIÓN Y SINCRONÍA SNTP)
// ============================================================================

void taskRxConsumer(void *pvParameters) {
  (void)pvParameters;
  kntx_packet_t pkt;

  for (;;) {
    if (xQueueReceive(g_rxQueue, &pkt, portMAX_DELAY) == pdTRUE) {
      if (pkt.node_id >= MAX_NODES) continue;

      uint32_t nowMs = millis();
      g_totalRxPkts++;

      float accelMag = sqrtf(pkt.accel[0] * pkt.accel[0] +
                             pkt.accel[1] * pkt.accel[1] +
                             pkt.accel[2] * pkt.accel[2]);
      bool stepSource = (pkt.node_id == NODE_ID_TIBIA) ||
                        (pkt.node_id == NODE_ID_PIE && !g_nodes[NODE_ID_TIBIA].online);
      if (pkt.node_id == NODE_ID_TIBIA) {
        if (accelMag > g_bleWindowMaxTibiaG) g_bleWindowMaxTibiaG = accelMag;
        if (accelMag >= IMPACT_THRESH_G && (nowMs - g_lastImpact3gMs) > 260) {
          g_impactEvents++;
          g_lastImpact3gMs = nowMs;
        }
      }
      if (stepSource) {
        g_dynBaseG = 0.98f * g_dynBaseG + 0.02f * accelMag;
        float swingSpan = g_swingMaxDeg - g_swingMinDeg;
        // Sensor unilateral (1 pierna): evitar doble conteo (talón + despegue de punta ~480 ms después).
        // En una misma pierna el intervalo entre contactos iniciales sucesivos es >= 720 ms caminando y >= 520 ms corriendo.
        bool isRunStrike  = (accelMag >= 2.25f) && (swingSpan >= 14.0f);
        bool isWalkStrike = (accelMag >= 1.38f) && ((accelMag - g_dynBaseG) >= 0.28f) && (swingSpan >= 18.0f);
        uint32_t minStepGapMs = isRunStrike ? 520U : 720U;
        if ((nowMs - g_lastStepMs) >= minStepGapMs && (isRunStrike || isWalkStrike)) {
          g_stepCount++;
          g_lastStepMs = nowMs;
          g_swingMinDeg = g_nodes[pkt.node_id].lastThetaDeg;
          g_swingMaxDeg = g_swingMinDeg;
        }
      }

      if (xSemaphoreTake(g_matrixMutex, pdMS_TO_TICKS(5)) == pdTRUE) {
        node_state_t &st = g_nodes[pkt.node_id];

        if (st.rxPackets > 0) {
          uint16_t expectedSeq = st.lastSeq + 1;
          if (pkt.seq_num != expectedSeq) {
            uint16_t diff = (uint16_t)(pkt.seq_num - expectedSeq);
            if (diff < 100) st.lostPackets += diff;
          }
        }

        int32_t jitterMs = abs((int32_t)nowMs - (int32_t)pkt.timestamp_ms);
        if (jitterMs > g_maxJitterMs && jitterMs < 5000) g_maxJitterMs = jitterMs;
        if (jitterMs > 5 && jitterMs < 5000) g_jitterExceeds++;

        st.data            = pkt;
        st.lastSeq         = pkt.seq_num;
        st.lastGatewayRxMs = nowMs;
        st.lastTimestampMs = pkt.timestamp_ms;
        st.presentInWindow = true;
        st.online          = true;
        st.rxPackets++;

        xSemaphoreGive(g_matrixMutex);
      }

      if (g_csvQueue != NULL) {
        xQueueSend(g_csvQueue, &pkt, 0);
      }
    }
  }
}

void taskSyncBroadcast(void *pvParameters) {
  (void)pvParameters;
  TickType_t xLastWakeTime = xTaskGetTickCount();
  uint32_t syncSeq = 0;

  for (;;) {
    vTaskDelayUntil(&xLastWakeTime, pdMS_TO_TICKS(SYNC_PERIOD_MS));

    kntx_sync_t syncMsg;
    syncMsg.msg_type    = KNTX_MSG_SYNC;
    syncMsg.gateway_ms  = millis();
    syncMsg.sync_seq    = syncSeq++;
    syncMsg.reset_calib = 0;

    esp_now_send(KNTX_BROADCAST_MAC, (uint8_t *)&syncMsg, sizeof(kntx_sync_t));
  }
}

// Tarea dedicada BLE en Núcleo 0 (mismo núcleo que BTC_TASK/Bluedroid):
// evita bloqueos cruzados Core 1 <-> Core 0 y evita saturar colas L2CAP con xQueueOverwrite(1).
void taskBleTxAndWatchdog(void *pvParameters) {
  (void)pvParameters;
  ble_tx_frame_t frame;
  uint32_t lastAdvCheckMs = 0;

  for (;;) {
    if (g_bleTxMailbox != NULL &&
        xQueueReceive(g_bleTxMailbox, &frame, pdMS_TO_TICKS(250)) == pdTRUE) {
      if (g_bleConnected && g_bleSubscribed && g_bleCharTx && frame.len > 0) {
        g_bleCharTx.notify((const uint8_t *)frame.buf, (size_t)frame.len);
      }
    }

    uint32_t nowMs = millis();
    if (g_bleServer && (nowMs - lastAdvCheckMs) >= 2500) {
      lastAdvCheckMs = nowMs;
      size_t connCnt = g_bleServer.getConnectedCount();
      g_bleConnected = (connCnt > 0);
      if (connCnt == 0) {
        g_bleSubscribed = false;
        g_bleRestartAdvAtMs = 0;
        BLEAdvertising adv = BLE.getAdvertising();
        if (adv && !adv.isAdvertising()) {
          adv.start();
          Serial.println("# [BLE] Publicidad KNTX_Gateway_S3 reactivada limpiamente (Core 0).");
        }
      } else if (!g_bleSubscribed && (int32_t)(nowMs - g_bleConnectMs) > 15000) {
        for (const auto &c : g_bleServer.getConnections()) {
          g_bleServer.disconnect(c.getHandle());
        }
        g_bleConnectMs = nowMs;
        Serial.println("# [BLE] Sesion GAP sin suscriptor liberada; reactivando publicidad...");
      }
    }
  }
}

// ============================================================================
// TAREAS FREERTOS - NÚCLEO 1 (LUMBAR SPI, MATRIZ, FAILSAFE, BLE Y CSV)
// ============================================================================

void taskMatrixAndOutput(void *pvParameters) {
  (void)pvParameters;
  TickType_t xLastWakeTime = xTaskGetTickCount();
  uint32_t windowTick = 0;

  for (;;) {
    vTaskDelayUntil(&xLastWakeTime, pdMS_TO_TICKS(WINDOW_MS));
    windowTick++;

    uint32_t nowMs = millis();

    // 0. Ejecutar recalibración lumbar local + tara diferida tras calibración en cuerpo
    if (g_pendingCalibAll) {
      g_pendingCalibAll = false;
      if (g_hasLocalBmi) lumBmiCalibrateFast(110);
      xLastWakeTime = xTaskGetTickCount();
    }
    if (g_calibTareAtMs != 0 && (int32_t)(millis() - g_calibTareAtMs) >= 0) {
      g_calibTareAtMs = 0;
      captureNeutralPose();
    }

    // 1. Auto-reintento si BMI160 Lumbar falló en arranque en caliente + lectura SPI 3 MHz (Node_ID = 0)
    static uint32_t lastLumRetryMs = 0;
    if (!g_hasLocalBmi && (nowMs - lastLumRetryMs) >= 1500) {
      lastLumRetryMs = nowMs;
      if (lumBmiWakeOnly()) {
        g_hasLocalBmi = true;
        lumBmiCalibrateFast(80);
        Serial.println("# [OK] BMI160 Lumbar recuperado automaticamente en SPI 3 MHz.");
        xLastWakeTime = xTaskGetTickCount();
      }
    }
    if (g_hasLocalBmi) {
      uint64_t nowUs = esp_timer_get_time();
      float dt = (float)(nowUs - g_lumLastSampleUs) * 1e-6f;
      g_lumLastSampleUs = nowUs;
      if (dt <= 0.0f || dt > 0.1f) dt = 0.01f;

      int16_t gxR, gyR, gzR, axR, ayR, azR;
      lumBmiReadRaw(gxR, gyR, gzR, axR, ayR, azR);
      bool badRaw = (axR == -1 && ayR == -1 && azR == -1) || (axR == 0 && ayR == 0 && azR == 0);
      if (badRaw) {
        g_lumBadStreak++;
        if (g_lumBadStreak >= 5) {
          g_lumBadStreak = 0;
          g_lumRecoverCount++;
          if (lumBmiWakeOnly()) {
            Serial.printf("# [RECOVER] BMI160 Lumbar reactivado en SPI 3 MHz (#%lu)\n", (unsigned long)g_lumRecoverCount);
          }
          g_lumLastSampleUs = esp_timer_get_time();
          xLastWakeTime = xTaskGetTickCount();
        }
      } else {
        g_lumBadStreak = 0;
        float gx = (float)gxR * GYR_LSB_TO_RADS - g_lumBias[0];
        float gy = (float)gyR * GYR_LSB_TO_RADS - g_lumBias[1];
        float gz = (float)gzR * GYR_LSB_TO_RADS - g_lumBias[2];
        float ax = (float)axR * ACC_LSB_TO_G;
        float ay = (float)ayR * ACC_LSB_TO_G;
        float az = (float)azR * ACC_LSB_TO_G;

        madgwickLumbarUpdate(gx, gy, gz, ax, ay, az, dt, adaptiveMadgwickBeta(ax, ay, az));

        kntx_packet_t lumPkt;
        lumPkt.msg_type     = KNTX_MSG_DATA;
        lumPkt.node_id      = NODE_ID_LUMBAR;
        lumPkt.timestamp_ms = nowMs;
        lumPkt.quat[0]      = g_lumQ[0];
        lumPkt.quat[1]      = g_lumQ[1];
        lumPkt.quat[2]      = g_lumQ[2];
        lumPkt.quat[3]      = g_lumQ[3];
        lumPkt.accel[0]     = ax;
        lumPkt.accel[1]     = ay;
        lumPkt.accel[2]     = az;
        lumPkt.calib_status = 3;
        lumPkt.seq_num      = g_lumSeq++;

        if (xSemaphoreTake(g_matrixMutex, pdMS_TO_TICKS(2)) == pdTRUE) {
          node_state_t &lum = g_nodes[NODE_ID_LUMBAR];
          lum.online          = true;
          lum.presentInWindow = true;
          lum.lastGatewayRxMs = nowMs;
          lum.lastTimestampMs = nowMs;
          lum.data            = lumPkt;
          lum.rxPackets++;
          xSemaphoreGive(g_matrixMutex);
        }

        if (g_csvQueue != NULL) {
          xQueueSend(g_csvQueue, &lumPkt, 0);
        }
      }
    }

    // 2. Snapshot de ventana, Failsafe y calibración sensor-segmento (Seel 2014 sin deriva yaw)
    uint8_t activeMask = 0;
    float thetaSeg[MAX_NODES] = {0.0f, 0.0f, 0.0f, 0.0f};
    kntx_quat_t qTibiaCal = {1, 0, 0, 0};
    kntx_quat_t qFemurCal = {1, 0, 0, 0};
    kntx_quat_t qPieCal   = {1, 0, 0, 0};

    if (xSemaphoreTake(g_matrixMutex, pdMS_TO_TICKS(3)) == pdTRUE) {
      uint32_t checkMs = millis();
      for (int i = 0; i < MAX_NODES; i++) {
        int32_t ageMs = (int32_t)(checkMs - g_nodes[i].lastGatewayRxMs);
        if (g_nodes[i].online && ageMs > NODE_TIMEOUT_MS) {
          g_nodes[i].online = false;
          g_nodes[i].presentInWindow = false;
          Serial.printf("# [FAILSAFE] Nodo %d desconectado a t=%lu ms (sin datos %ld ms) -> marcado NULL (BLE/FreeRTOS continuo).\n",
                        i, (unsigned long)checkMs, (long)ageMs);
        }
      }

      for (int id = 0; id < 4; id++) {
        if (g_nodes[id].online) {
          activeMask |= (1 << id);
          if (!g_nodes[id].sagittalReady) {
            kntx_quat_t q0 = kntx_quat_norm({g_nodes[id].data.quat[0], g_nodes[id].data.quat[1],
                                             g_nodes[id].data.quat[2], g_nodes[id].data.quat[3]});
            g_nodes[id].qCalibConj = kntx_quat_conj(q0);
            quatGravityLocal(q0, g_nodes[id].eUp);
            buildSagittalBasis(g_nodes[id]);
          }
          thetaSeg[id] = computeSegmentSagittalDeg(g_nodes[id]);
          g_nodes[id].lastThetaDeg = thetaSeg[id];
          if (id == NODE_ID_TIBIA || (id == NODE_ID_PIE && !g_nodes[NODE_ID_TIBIA].online)) {
            if (thetaSeg[id] < g_swingMinDeg) g_swingMinDeg = thetaSeg[id];
            if (thetaSeg[id] > g_swingMaxDeg) g_swingMaxDeg = thetaSeg[id];
          }

          // Seguimiento de pico durante calibración funcional ('f': 1 flexión / sentadilla)
          if (g_funcCalibActive) {
            kntx_quat_t q = kntx_quat_norm({g_nodes[id].data.quat[0], g_nodes[id].data.quat[1],
                                            g_nodes[id].data.quat[2], g_nodes[id].data.quat[3]});
            float gCur[3];
            quatGravityLocal(q, gCur);
            float d = vecDot3(g_nodes[id].eUp, gCur);
            if (d > 1.0f) d = 1.0f; else if (d < -1.0f) d = -1.0f;
            float tiltDeg = acosf(d) * (180.0f / (float)M_PI);
            if (tiltDeg > g_nodes[id].funcPeakDeg) {
              g_nodes[id].funcPeakDeg = tiltDeg;
              g_nodes[id].funcPeakG[0] = gCur[0];
              g_nodes[id].funcPeakG[1] = gCur[1];
              g_nodes[id].funcPeakG[2] = gCur[2];
            }
          }
        }
        g_nodes[id].presentInWindow = false;
      }

      // Finalizar calibración funcional tras 3.5 s
      if (g_funcCalibActive && (int32_t)(checkMs - g_funcCalibEndMs) >= 0) {
        g_funcCalibActive = false;
        for (int id = 0; id < 4; id++) {
          if (g_nodes[id].online && g_nodes[id].funcPeakDeg >= 12.0f) {
            float u[3];
            vecCross3(g_nodes[id].eUp, g_nodes[id].funcPeakG, u);
            if (vecNorm3(u)) {
              // En flexión de rodilla/sentadilla: Fémur/Lumbar giran CCW (+), Tibia/Pie pliegan CW (-)
              float sgn = (id == NODE_ID_TIBIA || id == NODE_ID_PIE) ? -1.0f : 1.0f;
              g_nodes[id].uHinge[0] = sgn * u[0];
              g_nodes[id].uHinge[1] = sgn * u[1];
              g_nodes[id].uHinge[2] = sgn * u[2];
              buildSagittalBasis(g_nodes[id]);
              Serial.printf("# [FUNC-CALIB] N%d alineado (pico=%.1f deg | u=[%.2f,%.2f,%.2f])\n",
                            id, g_nodes[id].funcPeakDeg,
                            g_nodes[id].uHinge[0], g_nodes[id].uHinge[1], g_nodes[id].uHinge[2]);
            }
          }
        }
        Serial.println("# [FUNC-CALIB] Calibracion funcional 3D completada.");
      }

      if (g_nodes[NODE_ID_TIBIA].online) {
        kntx_quat_t q = {g_nodes[NODE_ID_TIBIA].data.quat[0], g_nodes[NODE_ID_TIBIA].data.quat[1],
                         g_nodes[NODE_ID_TIBIA].data.quat[2], g_nodes[NODE_ID_TIBIA].data.quat[3]};
        qTibiaCal = kntx_quat_mul(g_nodes[NODE_ID_TIBIA].qCalibConj, q);
      }
      if (g_nodes[NODE_ID_FEMUR].online) {
        kntx_quat_t q = {g_nodes[NODE_ID_FEMUR].data.quat[0], g_nodes[NODE_ID_FEMUR].data.quat[1],
                         g_nodes[NODE_ID_FEMUR].data.quat[2], g_nodes[NODE_ID_FEMUR].data.quat[3]};
        qFemurCal = kntx_quat_mul(g_nodes[NODE_ID_FEMUR].qCalibConj, q);
      }
      if (g_nodes[NODE_ID_PIE].online) {
        kntx_quat_t q = {g_nodes[NODE_ID_PIE].data.quat[0], g_nodes[NODE_ID_PIE].data.quat[1],
                         g_nodes[NODE_ID_PIE].data.quat[2], g_nodes[NODE_ID_PIE].data.quat[3]};
        qPieCal = kntx_quat_mul(g_nodes[NODE_ID_PIE].qCalibConj, q);
      }
      xSemaphoreGive(g_matrixMutex);
    }

    // 3. Cinemática sagital en tiempo real (Seel 2014): Rodilla (Fémur-Tibia) y Tobillo (Pie-Tibia)
    float kneeAngleDeg  = NAN;
    float ankleAngleDeg = NAN;
    kntx_quat_t qRelKnee  = {1, 0, 0, 0};
    kntx_quat_t qRelAnkle = {1, 0, 0, 0};

    bool tibiaOn = (activeMask & (1 << NODE_ID_TIBIA)) != 0;
    bool femurOn = (activeMask & (1 << NODE_ID_FEMUR)) != 0;
    bool pieOn   = (activeMask & (1 << NODE_ID_PIE))   != 0;

    if (tibiaOn && femurOn) {
      computeJointFlexionDeg(qFemurCal, qTibiaCal, &qRelKnee);
      kneeAngleDeg = thetaSeg[NODE_ID_FEMUR] - thetaSeg[NODE_ID_TIBIA];
    } else if (tibiaOn && g_nodes[NODE_ID_FEMUR].rxPackets > 0 &&
               (int32_t)(nowMs - g_nodes[NODE_ID_FEMUR].lastGatewayRxMs) < 1200) {
      // Micro-corte de Fémur al caminar: mantener último ángulo en vez de saltar
      kneeAngleDeg = g_nodes[NODE_ID_FEMUR].lastThetaDeg - thetaSeg[NODE_ID_TIBIA];
    } else if (tibiaOn) {
      kntx_quat_t qIdent = {1, 0, 0, 0};
      computeJointFlexionDeg(qIdent, qTibiaCal, &qRelKnee);
      kneeAngleDeg = -thetaSeg[NODE_ID_TIBIA];
    }

    if (tibiaOn && pieOn) {
      computeJointFlexionDeg(qTibiaCal, qPieCal, &qRelAnkle);
      ankleAngleDeg = thetaSeg[NODE_ID_PIE] - thetaSeg[NODE_ID_TIBIA];
    }

    // 4. Exportación CSV íntegra (RF-08 + Tobillo) sin bloqueo en modo batería
    if (g_csvMode && g_csvQueue != NULL) {
      kntx_packet_t csvPkt;
      while (xQueueReceive(g_csvQueue, &csvPkt, 0) == pdTRUE) {
        if (Serial.availableForWrite() >= 96) {
          Serial.printf("%lu,%u,%.5f,%.5f,%.5f,%.5f,%.4f,%.4f,%.4f,%u,%.2f,%.2f\n",
                        (unsigned long)csvPkt.timestamp_ms,
                        csvPkt.node_id,
                        csvPkt.quat[0], csvPkt.quat[1], csvPkt.quat[2], csvPkt.quat[3],
                        csvPkt.accel[0], csvPkt.accel[1], csvPkt.accel[2],
                        csvPkt.calib_status,
                        isnan(kneeAngleDeg)  ? 0.0f : kneeAngleDeg,
                        isnan(ankleAngleDeg) ? 0.0f : ankleAngleDeg);
        }
      }
    } else if (g_csvQueue != NULL) {
      xQueueReset(g_csvQueue);
    }

    // 5. Encolado BLE 5.0 sin bloqueo (25 Hz) desde Core 1 hacia Core 0 vía Mailbox de 1 slot
    if (g_bleConnected && g_bleSubscribed && g_bleTxMailbox != NULL && ((windowTick % 4) == 0)) {
      float tAx = g_nodes[NODE_ID_TIBIA].data.accel[0];
      float tAy = g_nodes[NODE_ID_TIBIA].data.accel[1];
      float tAz = g_nodes[NODE_ID_TIBIA].data.accel[2];
      float tibiaInstG = tibiaOn ? sqrtf(tAx*tAx + tAy*tAy + tAz*tAz) : 1.0f;
      float peakG = g_bleWindowMaxTibiaG;
      if (!tibiaOn) peakG = 1.0f;
      g_bleWindowMaxTibiaG = tibiaInstG;
      float hipDeg    = femurOn ? thetaSeg[NODE_ID_FEMUR]  : 0.0f;
      float pelvisDeg = (activeMask & (1 << NODE_ID_LUMBAR)) ? thetaSeg[NODE_ID_LUMBAR] : 0.0f;
      ble_tx_frame_t frame;
      int n = snprintf(frame.buf, sizeof(frame.buf), "%lu,%u,%.1f,%.1f,%.1f,%.1f,%.2f,%.1f,%.1f,%lu,%u,%u,%u,%u",
                       (unsigned long)nowMs, activeMask,
                       isnan(kneeAngleDeg)  ? 0.0f : kneeAngleDeg,
                       isnan(ankleAngleDeg) ? 0.0f : ankleAngleDeg,
                       hipDeg, pelvisDeg, peakG,
                       tibiaOn ? thetaSeg[NODE_ID_TIBIA] : 0.0f,
                       pieOn   ? thetaSeg[NODE_ID_PIE]   : 0.0f,
                       (unsigned long)g_stepCount,
                       g_nodes[0].measuredHz, g_nodes[1].measuredHz,
                       g_nodes[2].measuredHz, g_nodes[3].measuredHz);
      if (n > 0) {
        frame.len = (uint8_t)(n < (int)(sizeof(frame.buf) - 1) ? n : (int)(sizeof(frame.buf) - 1));
        xQueueOverwrite(g_bleTxMailbox, &frame);
      }
    }

    // Frecuencia real por nodo cada 1 s
    if ((windowTick % 100) == 0) {
      for (int id = 0; id < 4; id++) {
        uint32_t d = g_nodes[id].rxPackets - g_nodes[id].prevSecPkts;
        g_nodes[id].prevSecPkts = g_nodes[id].rxPackets;
        g_nodes[id].measuredHz = (uint16_t)(d > 120 ? 120 : d);
      }
    }

    // 6. Reporte de salud cada 2 s
    if ((windowTick % 200) == 0) {
      UBaseType_t freeSpaces = uxQueueSpacesAvailable(g_rxQueue);
      Serial.printf("# [SALUD KNTX] Cola=%u/%d | Overflows=%lu | TotalRX=%lu | MaxJitter=%ld ms | Mask=0x%02X | Rodilla=%.2f deg | Tobillo=%.2f deg | LumbarSPI=%lu us | BLE=%s\n",
                    (unsigned int)freeSpaces, RX_QUEUE_LEN,
                    (unsigned long)g_queueOverflows,
                    (unsigned long)g_totalRxPkts,
                    (long)g_maxJitterMs,
                    activeMask,
                    isnan(kneeAngleDeg)  ? 0.0f : kneeAngleDeg,
                    isnan(ankleAngleDeg) ? 0.0f : ankleAngleDeg,
                    (unsigned long)g_lumLastSpiUs,
                    g_bleConnected ? "CONNECTED" : "ADVERTISING");
      g_maxJitterMs = 0;
    }
  }
}

// ============================================================================
// SETUP Y LOOP (GESTIÓN DE COMANDOS INTERACTIVOS SIN BLOQUEO)
// ============================================================================

void setup() {
  // 80 MHz Dual-Core: sobra >95% de CPU para SPI 3 MHz + Madgwick + Seel 2014,
  // reduce ~42 mA continuos y evita caídas por dropout del AMS1117-3.3 en batería LiPo (HW-373 -> Pin 5V).
  setCpuFrequencyMhz(80);
  Serial.begin(921600);
  Serial.setTxBufferSize(8192);
  pinMode(PIN_RX_LAT_TRIG, OUTPUT);
  digitalWrite(PIN_RX_LAT_TRIG, LOW);

  uint32_t t0 = millis();
  while (!Serial && (millis() - t0 < 1200)) { }

  esp_reset_reason_t rstReason = esp_reset_reason();

  for (int i = 0; i < MAX_NODES; i++) {
    memset(&g_nodes[i], 0, sizeof(node_state_t));
    g_nodes[i].qCalibConj = {1.0f, 0.0f, 0.0f, 0.0f};
  }

  initDefaultHingeAxes();

  g_rxQueue      = xQueueCreate(RX_QUEUE_LEN, sizeof(kntx_packet_t));
  g_csvQueue     = xQueueCreate(CSV_QUEUE_LEN, sizeof(kntx_packet_t));
  g_bleTxMailbox = xQueueCreate(1, sizeof(ble_tx_frame_t));
  g_matrixMutex  = xSemaphoreCreateMutex();

  // En ESP32 Core 4.x WiFi.mode(WIFI_STA) inicia la interfaz de forma asíncrona:
  // es indispensable esperar WiFi.STA.started() antes de fijar canal, potencia y leer MAC.
  WiFi.persistent(false);
  WiFi.mode(WIFI_STA);
  uint32_t wifiWaitT0 = millis();
  while (!WiFi.STA.started() && (millis() - wifiWaitT0 < 1500)) {
    delay(10);
  }
  WiFi.setSleep(true); // WIFI_PS_MIN_MODEM requerido por el árbitro de coexistencia Wi-Fi + BLE 5.0
  // La S3 solo transmite 1 trama sync de 10 B por segundo a <1.2 m en el cuerpo (RX sensibilidad = 100% máxima):
  // 8.5 dBm elimina picos de corriente de ~290 mA en batería LiPo + AMS1117-3.3.
  WiFi.setTxPower(WIFI_POWER_8_5dBm);
  esp_wifi_disconnect();
  WiFi.setChannel(KNTX_ESPNOW_CHANNEL, WIFI_SECOND_CHAN_NONE);
  esp_wifi_set_channel(KNTX_ESPNOW_CHANNEL, WIFI_SECOND_CHAN_NONE);

  Serial.println("# ========================================================");
  Serial.println("#  KNTX GATEWAY CENTRAL (ESP32-S3) - PC5 v3.1 (DUAL-CORE LOW-DROPOUT)");
  Serial.print("#  MAC DEL GATEWAY: ");
  Serial.print(WiFi.macAddress());
  Serial.printf(" | Canal Wi-Fi: %d | CPU: %lu MHz | LastReset: %d\n",
                (int)WiFi.channel(), (unsigned long)getCpuFrequencyMhz(), (int)rstReason);
  Serial.println("#  Comandos: 'c'=N-Pose | 'f'=Func 3D | 't'=Tara | 'r'=CSV | 'g'=Salud");
  Serial.println("# ========================================================");

  if (esp_now_init() != ESP_OK) {
    Serial.println("# [ERROR] No se pudo inicializar ESP-NOW en Gateway.");
  } else {
    esp_now_set_wake_window(65535); // Ventana RX continua para 400 pkt/s en coexistencia con BLE
    esp_now_register_recv_cb(onEspNowRecv);
    esp_now_peer_info_t bcastPeer = {};
    memcpy(bcastPeer.peer_addr, KNTX_BROADCAST_MAC, 6);
    bcastPeer.channel = KNTX_ESPNOW_CHANNEL;
    bcastPeer.encrypt = false;
    esp_now_add_peer(&bcastPeer);
  }

  if (BLE.begin("KNTX_Gateway_S3")) {
    BLE.setPower(3); // +3 dBm: alcance sólido ~10 m con ~110 mA menos de pico que +9 dBm en batería LiPo
    g_bleServer = BLE.createServer();
    if (g_bleServer) {
      g_bleServer.advertiseOnDisconnect(true);
      g_bleServer.onConnect([](BLEServer s, const BLEConnInfo &conn) {
        (void)s; (void)conn;
        g_bleConnected = true;
        g_bleSubscribed = false;
        g_bleConnectMs = millis();
        g_bleRestartAdvAtMs = 0;
      });
      g_bleServer.onDisconnect([](BLEServer s, const BLEConnInfo &conn, uint8_t reason) {
        (void)conn; (void)reason;
        g_bleConnected = (s.getConnectedCount() > 0);
        if (!g_bleConnected) {
          g_bleSubscribed = false;
          g_bleRestartAdvAtMs = millis() + 500;
        }
      });
      BLEService svc = g_bleServer.createService(KNTX_BLE_SVC_UUID);
      if (svc) {
        g_bleCharTx = svc.createCharacteristic(
            KNTX_BLE_CHR_UUID,
            BLEProperty::Read | BLEProperty::Notify,
            BLEPermission::ReadOpen);
        if (g_bleCharTx) {
          g_bleCharTx.onSubscribe([](BLECharacteristic &chr, const BLEConnInfo &conn, uint16_t subValue) {
            (void)chr; (void)conn;
            g_bleSubscribed = (subValue != 0);
          });
        }
        g_bleCharRx = svc.createCharacteristic(
            KNTX_BLE_CMD_UUID,
            BLEProperty::Write | BLEProperty::WriteNR,
            BLEPermission::WriteOpen);
        if (g_bleCharRx) {
          g_bleCharRx.onWrite([](BLECharacteristic &chr, const BLEConnInfo &conn) {
            (void)conn;
            size_t len = 0;
            const uint8_t *data = chr.getValue(&len);
            if (data && len >= 1) {
              g_bleCmdPending = (char)data[0];
            }
          });
        }
      }
      g_bleServer.start();
      BLEAdvertising adv = BLE.getAdvertising();
      adv.addServiceUUID(KNTX_BLE_SVC_UUID);
      adv.setScanResponse(true);
      adv.setMinPreferred(0x10); // 20 ms .. 40 ms: ideal para 25 Hz BLE + 400 Hz ESP-NOW sin saturar radio
      adv.setMaxPreferred(0x20);
      adv.start();
      Serial.printf("# [OK] BLE 5.0 KNTX_Gateway_S3 (%s) emitiendo publicidad (+3 dBm, Core 0).\n",
                    BLE.getAddress().toString().c_str());
    }
  } else {
    Serial.println("# [WARN] BLE no pudo inicializar; continuando con ESP-NOW + USB CSV.");
  }

  // Inicializar Bosch BMI160 Lumbar por SPI a 3 MHz
  g_hasLocalBmi = initLocalLumbarBmi160();

  // Encabezado oficial CSV según RF-08 + Tobillo (PC5)
  Serial.println("Timestamp_ms,Node_ID,Quat_W,Quat_X,Quat_Y,Quat_Z,Accel_X,Accel_Y,Accel_Z,Calib_Status,Knee_Deg,Ankle_Deg");

  // Arquitectura Dual-Core estricta:
  //  - Núcleo 0: Radio ESP-NOW + Sync SNTP + BLE TX/Watchdog (junto a BTC_TASK/Bluedroid)
  //  - Núcleo 1: SPI 3 MHz Lumbar + Madgwick + Matriz Cinemática 100 Hz + CSV
  xTaskCreatePinnedToCore(taskRxConsumer,       "RxConsumer",   4096, NULL, 4, NULL, 0);
  xTaskCreatePinnedToCore(taskSyncBroadcast,    "SyncBcast",    4096, NULL, 3, NULL, 0);
  xTaskCreatePinnedToCore(taskBleTxAndWatchdog, "BleCore0",     4096, NULL, 2, NULL, 0);
  xTaskCreatePinnedToCore(taskMatrixAndOutput,  "MatrixOutput", 8192, NULL, 3, NULL, 1);
}

void loop() {

  char cmd = 0;
  if (g_bleCmdPending != 0) {
    cmd = g_bleCmdPending;
    g_bleCmdPending = 0;
  } else if (Serial.available()) {
    cmd = Serial.read();
  }
  if (cmd != 0) {
    char c = cmd;
    if (c == 'c' || c == 'C') {
      triggerInBodyCalibration();
    } else if (c == 'f' || c == 'F') {
      startFunctionalCalib();
    } else if (c == 't' || c == 'T') {
      captureNeutralPose();
    } else if (c == '0') {
      g_stepCount = 0; g_impactEvents = 0;
      Serial.println("# [RESET] Contador de pasos e impactos en 0.");
    } else if (c == 'r' || c == 'R') {
      g_csvMode = !g_csvMode;
      Serial.printf("# [MODO] Exportacion CSV por Serial: %s\n", g_csvMode ? "ACTIVA" : "PAUSADA");
    } else if (c == 'x' || c == 'X') {
      g_flexAxis = 0; Serial.println("# [EJE] Eje articular activo: X");
    } else if (c == 'y' || c == 'Y') {
      g_flexAxis = 1; Serial.println("# [EJE] Eje articular activo: Y");
    } else if (c == 'z' || c == 'Z') {
      g_flexAxis = 2; Serial.println("# [EJE] Eje articular activo: Z");
    } else if (c == 'g' || c == 'G') {
      Serial.printf("# [DIAG] Cola=%u/%d | Overflows=%lu | TotalRX=%lu | Impactos>3g=%lu | Lumbar=%s\n",
                    (unsigned int)uxQueueSpacesAvailable(g_rxQueue),
                    RX_QUEUE_LEN,
                    (unsigned long)g_queueOverflows,
                    (unsigned long)g_totalRxPkts,
                    (unsigned long)g_impactEvents,
                    g_hasLocalBmi ? "BMI160-SPI-OK" : "OFF");
    }
  }
  vTaskDelay(pdMS_TO_TICKS(50));
}
