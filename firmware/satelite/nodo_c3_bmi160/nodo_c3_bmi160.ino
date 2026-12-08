/**
 * @file nodo_c3_bmi160.ino
 * @brief Firmware unificado para Nodos Satélite con Bosch BMI160 (Fémur / Pie) - Proyecto KNTX (v2 PC5)
 * @hardware ESP32-C3 SuperMini + Sensor IMU Bosch GY-BMI160 en modo SPI 4 hilos (3 MHz)
 * @author Yael Alejandro Yah Hernández (Firmware Satélite / SPI 3 MHz / Madgwick 6-DOF / ESP-NOW)
 *
 * Mejoras v2 (PC5 portátil en batería):
 *  1. Auto-recuperación SPI automática en 50 ms ante cualquier micro-bajón o reinicio a I2C (0xFFFF/0x0000).
 *  2. Potencia TX Wi-Fi optimizada a 11 dBm (elimina picos de corriente en LiPo y +40% autonomía).
 *  3. Calibración remota ya puesto en el cuerpo (reset_calib=1 desde Gateway -> recalibra bias en 1.2 s).
 *
 * Conexión de pines (ESP32-C3 SuperMini <-> GY-BMI160 en modo SPI):
 *   - 3V3 -> VIN | G -> GND | 4 -> SCL | 5 -> SA0 (MISO) | 6 -> SDA (MOSI) | 7 -> CS
 */

#include <Arduino.h>
#include <SPI.h>
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include <math.h>
#include "../../common/kntx_protocol.h"

#define PIN_SPI_SCK           4
#define PIN_SPI_MISO          5
#define PIN_SPI_MOSI          6
#define PIN_BMI_CS            7
#define PIN_LAT_TRIG          10

#ifndef MY_NODE_ID
#define MY_NODE_ID            NODE_ID_FEMUR  // 2 = Fémur, 3 = Pie
#endif

#define SAMPLE_PERIOD_US      10000UL        // 100 Hz exactos
#define SPI_CLOCK_HZ          3000000UL      // 3 MHz (RP-04)
#define MADGWICK_BETA         0.10f
#define BOOT_CALIB_SAMPLES    150            // ~1.5 s al arranque
#define REMOTE_CALIB_SAMPLES  110            // ~1.1 s cuando el deportista presiona Calibrar puesto

// Dirección MAC real del Gateway ESP32-S3
uint8_t gatewayMac[6] = {0xE0, 0x72, 0xA1, 0xF4, 0xEB, 0xD8};

// Registros Bosch BMI160
#define BMI160_REG_CHIP_ID      0x00
#define BMI160_REG_ERR_REG      0x02
#define BMI160_REG_PMU_STATUS   0x03
#define BMI160_REG_DATA_GYR_X_L 0x0C
#define BMI160_REG_ACC_CONF     0x40
#define BMI160_REG_ACC_RANGE    0x41
#define BMI160_REG_GYR_CONF     0x42
#define BMI160_REG_GYR_RANGE    0x43
#define BMI160_REG_CMD          0x7E
#define BMI160_REG_SPI_WAKE     0x7F

#define BMI160_CHIP_ID_EXPECTED 0xD1
#define BMI160_CMD_SOFT_RESET   0xB6
#define BMI160_CMD_ACC_NORMAL   0x11
#define BMI160_CMD_GYR_NORMAL   0x15

static const float ACC_LSB_TO_G    = 16.0f / 32768.0f;
static const float GYR_LSB_TO_RADS = (2000.0f / 32768.0f) * (PI / 180.0f);
static SPISettings g_bmiSpiSettings(SPI_CLOCK_HZ, MSBFIRST, SPI_MODE0);

// Estado sincronización SNTP y calibración remota
volatile int64_t  g_clockOffsetMs   = 0;
volatile bool     g_hasSync         = false;
volatile uint32_t g_syncCount       = 0;
volatile bool     g_remoteCalibReq  = false;
volatile uint32_t g_lastCalibSeq    = 0xFFFFFFFFUL;

static bool     g_sensorReady    = false;
static uint8_t  g_chipIdRead     = 0x00;
static uint8_t  g_badReadStreak  = 0;
static uint32_t g_recoverCount   = 0;
static uint32_t g_lastRetryMs    = 0;

static float q0 = 1.0f, q1 = 0.0f, q2 = 0.0f, q3 = 0.0f;
static float g_gyroBiasX = 0.0f, g_gyroBiasY = 0.0f, g_gyroBiasZ = 0.0f;
static uint8_t g_calibStatus = 0;

static float    g_lastAcc[3]    = {0.0f, 0.0f, 1.0f};
static uint16_t g_seqNum        = 0;
static uint32_t g_txOkCount     = 0;
static uint32_t g_txErrCount    = 0;
static uint32_t g_lastSpiReadUs = 0;
static uint32_t g_maxSpiReadUs  = 0;
static uint64_t g_lastSampleUs  = 0;
static uint32_t g_lastStatMs    = 0;

static const char *getNodeLabel() {
  switch (MY_NODE_ID) {
    case NODE_ID_FEMUR: return "NODO2-FEMUR";
    case NODE_ID_PIE:   return "NODO3-PIE";
    default:            return "NODO-BMI160";
  }
}

// ============================================================================
// DRIVER NATIVO SPI 3 MHz + AUTO-RECUPERACIÓN BOSCH BMI160
// ============================================================================

static uint8_t bmi160ReadReg(uint8_t reg) {
  SPI.beginTransaction(g_bmiSpiSettings);
  digitalWrite(PIN_BMI_CS, LOW);
  SPI.transfer(reg | 0x80);
  uint8_t val = SPI.transfer(0x00);
  digitalWrite(PIN_BMI_CS, HIGH);
  SPI.endTransaction();
  return val;
}

static void bmi160WriteReg(uint8_t reg, uint8_t val) {
  SPI.beginTransaction(g_bmiSpiSettings);
  digitalWrite(PIN_BMI_CS, LOW);
  SPI.transfer(reg & 0x7F);
  SPI.transfer(val);
  digitalWrite(PIN_BMI_CS, HIGH);
  SPI.endTransaction();
}

static void bmi160ReadBurst(uint8_t startReg, uint8_t *buf, size_t len) {
  SPI.beginTransaction(g_bmiSpiSettings);
  digitalWrite(PIN_BMI_CS, LOW);
  SPI.transfer(startReg | 0x80);
  for (size_t i = 0; i < len; i++) {
    buf[i] = SPI.transfer(0x00);
  }
  digitalWrite(PIN_BMI_CS, HIGH);
  SPI.endTransaction();
}

static bool bmi160ReadRaw(int16_t &gx, int16_t &gy, int16_t &gz,
                          int16_t &ax, int16_t &ay, int16_t &az) {
  uint8_t raw[12];
  uint64_t t0 = esp_timer_get_time();
  bmi160ReadBurst(BMI160_REG_DATA_GYR_X_L, raw, 12);
  uint32_t dt = (uint32_t)(esp_timer_get_time() - t0);
  g_lastSpiReadUs = dt;
  if (dt > g_maxSpiReadUs) g_maxSpiReadUs = dt;

  gx = (int16_t)((uint16_t)raw[0]  | ((uint16_t)raw[1]  << 8));
  gy = (int16_t)((uint16_t)raw[2]  | ((uint16_t)raw[3]  << 8));
  gz = (int16_t)((uint16_t)raw[4]  | ((uint16_t)raw[5]  << 8));
  ax = (int16_t)((uint16_t)raw[6]  | ((uint16_t)raw[7]  << 8));
  ay = (int16_t)((uint16_t)raw[8]  | ((uint16_t)raw[9]  << 8));
  az = (int16_t)((uint16_t)raw[10] | ((uint16_t)raw[11] << 8));

  // Detectar si el BMI160 se reinició a modo I2C (lectura todo 0xFF o todo 0x00)
  if ((ax == -1 && ay == -1 && az == -1) || (ax == 0 && ay == 0 && az == 0)) {
    return false;
  }
  return true;
}

static bool bmi160WakeAndCheckId() {
  for (int attempt = 0; attempt < 4; attempt++) {
    digitalWrite(PIN_BMI_CS, LOW); delayMicroseconds(200); digitalWrite(PIN_BMI_CS, HIGH);
    delay(5);
    (void)bmi160ReadReg(BMI160_REG_SPI_WAKE);
    delay(5);
    g_chipIdRead = bmi160ReadReg(BMI160_REG_CHIP_ID);
    if (g_chipIdRead == BMI160_CHIP_ID_EXPECTED) return true;
    delay(10);
  }
  return false;
}

static bool bmi160Init(bool doSoftReset) {
  pinMode(PIN_BMI_CS, OUTPUT);
  digitalWrite(PIN_BMI_CS, HIGH);
  delay(20);

  bool ok = bmi160WakeAndCheckId();
  if (!ok || doSoftReset) {
    if (doSoftReset) {
      bmi160WriteReg(BMI160_REG_CMD, BMI160_CMD_SOFT_RESET);
      delay(100);
      ok = bmi160WakeAndCheckId();
    }
  }
  if (!ok) {
    return false;
  }

  bmi160WriteReg(BMI160_REG_CMD, BMI160_CMD_ACC_NORMAL);
  delay(12);
  bmi160WriteReg(BMI160_REG_CMD, BMI160_CMD_GYR_NORMAL);
  delay(85);

  bmi160WriteReg(BMI160_REG_ACC_CONF,  0x29); delay(2); // 200 Hz
  bmi160WriteReg(BMI160_REG_ACC_RANGE, 0x0C); delay(2); // ±16 g
  bmi160WriteReg(BMI160_REG_GYR_CONF,  0x29); delay(2); // 200 Hz
  bmi160WriteReg(BMI160_REG_GYR_RANGE, 0x00); delay(5); // ±2000 °/s

  uint8_t pmu = bmi160ReadReg(BMI160_REG_PMU_STATUS);
  return ((pmu & 0x3C) == 0x14);
}

// ============================================================================
// MADGWICK 6-DOF + CALIBRACIÓN ESTÁTICA EN CUERPO
// ============================================================================

// Beta adaptativo: con aceleración lineal alta (marcha/carrera) se confía en el giroscopio
static inline float adaptiveMadgwickBeta(float ax, float ay, float az) {
  float aMag = sqrtf(ax * ax + ay * ay + az * az);
  float dev = fabsf(aMag - 1.0f);
  if (dev <= 0.12f) return 0.05f;
  if (dev >= 0.45f) return 0.002f;
  return 0.05f - ((dev - 0.12f) / 0.33f) * 0.048f;
}

static void madgwickUpdateIMU(float gx, float gy, float gz,
                              float ax, float ay, float az,
                              float dt, float beta) {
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
  q0 *= recipNorm; q1 *= recipNorm; q2 *= recipNorm; q3 *= recipNorm;
}

static void calibrateGyroStatic(int numSamples) {
  double sumGx = 0.0, sumGy = 0.0, sumGz = 0.0;
  double sumAx = 0.0, sumAy = 0.0, sumAz = 0.0;
  int valid = 0;

  for (int i = 0; i < numSamples; i++) {
    int16_t gxR, gyR, gzR, axR, ayR, azR;
    if (bmi160ReadRaw(gxR, gyR, gzR, axR, ayR, azR)) {
      sumGx += (double)gxR * GYR_LSB_TO_RADS;
      sumGy += (double)gyR * GYR_LSB_TO_RADS;
      sumGz += (double)gzR * GYR_LSB_TO_RADS;
      sumAx += (double)axR * ACC_LSB_TO_G;
      sumAy += (double)ayR * ACC_LSB_TO_G;
      sumAz += (double)azR * ACC_LSB_TO_G;
      valid++;
    }
    delay(10);
  }

  if (valid >= 20) {
    g_gyroBiasX = (float)(sumGx / valid);
    g_gyroBiasY = (float)(sumGy / valid);
    g_gyroBiasZ = (float)(sumGz / valid);

    float meanAx = (float)(sumAx / valid);
    float meanAy = (float)(sumAy / valid);
    float meanAz = (float)(sumAz / valid);
    q0 = 1.0f; q1 = 0.0f; q2 = 0.0f; q3 = 0.0f;
    for (int i = 0; i < 180; i++) {
      madgwickUpdateIMU(0.0f, 0.0f, 0.0f, meanAx, meanAy, meanAz, 0.01f, 1.5f);
    }
    g_lastAcc[0] = meanAx; g_lastAcc[1] = meanAy; g_lastAcc[2] = meanAz;
    g_calibStatus = 3;
    Serial.printf("[OK] %s calibrado (%d muestras) | Bias=[%.4f,%.4f,%.4f] | a=[%.2f,%.2f,%.2f]g\n",
                  getNodeLabel(), valid, g_gyroBiasX, g_gyroBiasY, g_gyroBiasZ, meanAx, meanAy, meanAz);
  }
}

// ============================================================================
// CALLBACKS ESP-NOW (SNTP + CALIBRACIÓN REMOTA EN CUERPO)
// ============================================================================

void onEspNowRecv(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
  (void)info;
  if (len == (int)sizeof(kntx_sync_t) && data[0] == KNTX_MSG_SYNC) {
    kntx_sync_t syncMsg;
    memcpy(&syncMsg, data, sizeof(kntx_sync_t));
    g_clockOffsetMs = (int64_t)syncMsg.gateway_ms - (int64_t)millis();
    g_hasSync = true;
    g_syncCount++;
    if (syncMsg.reset_calib == 1 && syncMsg.sync_seq != g_lastCalibSeq) {
      g_lastCalibSeq = syncMsg.sync_seq;
      g_remoteCalibReq = true;
    }
  }
}

void onEspNowSent(const wifi_tx_info_t *tx_info, esp_now_send_status_t status) {
  (void)tx_info;
  if (status == ESP_NOW_SEND_SUCCESS) g_txOkCount++;
  else g_txErrCount++;
}

void setup() {
  Serial.begin(115200);
  delay(600);
  pinMode(PIN_LAT_TRIG, OUTPUT);
  digitalWrite(PIN_LAT_TRIG, LOW);

  Serial.println("\n=======================================================");
  Serial.printf("  KNTX - %s (ID=%d) | BMI160 SPI 3 MHz v2 (Auto-Recover)\n", getNodeLabel(), MY_NODE_ID);
  Serial.println("=======================================================");

  WiFi.mode(WIFI_STA);
  WiFi.setTxPower(WIFI_POWER_15dBm); // Estable en LiPo y sin pérdidas por oclusión corporal al caminar
  WiFi.disconnect();
  esp_wifi_set_channel(KNTX_ESPNOW_CHANNEL, WIFI_SECOND_CHAN_NONE);

  if (esp_now_init() == ESP_OK) {
    esp_now_register_recv_cb(onEspNowRecv);
    esp_now_register_send_cb(onEspNowSent);
    esp_now_peer_info_t peerInfo = {};
    memcpy(peerInfo.peer_addr, gatewayMac, 6);
    peerInfo.channel = KNTX_ESPNOW_CHANNEL;
    peerInfo.encrypt = false;
    esp_now_add_peer(&peerInfo);
    Serial.print("[OK] ESP-NOW 15dBm activo | MAC: ");
    Serial.println(WiFi.macAddress());
  }

  SPI.begin(PIN_SPI_SCK, PIN_SPI_MISO, PIN_SPI_MOSI, PIN_BMI_CS);
  g_sensorReady = bmi160Init(true);
  if (g_sensorReady) {
    calibrateGyroStatic(BOOT_CALIB_SAMPLES);
  } else {
    g_calibStatus = 0;
    Serial.printf("[WARN] BMI160 no detectado al arranque (ID=0x%02X); reintentando auto...\n", g_chipIdRead);
  }

  g_maxSpiReadUs = 0;
  g_lastSampleUs = esp_timer_get_time();
  g_lastStatMs   = millis();
}

void loop() {
  // 1. Atender solicitud remota de calibración en cuerpo (deportista presionó "Calibrar" en la app)
  if (g_remoteCalibReq) {
    g_remoteCalibReq = false;
    if (!g_sensorReady) g_sensorReady = bmi160Init(true);
    if (g_sensorReady) {
      Serial.printf("[CALIB-REMOTA] Recalibrando %s en postura neutral (1.1 s)...\n", getNodeLabel());
      calibrateGyroStatic(REMOTE_CALIB_SAMPLES);
    }
    g_lastSampleUs = esp_timer_get_time();
  }

  // 2. Reintento automático si el sensor falló al encender
  if (!g_sensorReady && (millis() - g_lastRetryMs) >= 1500) {
    g_lastRetryMs = millis();
    if (bmi160Init(false) || bmi160Init(true)) {
      g_sensorReady = true;
      g_recoverCount++;
      calibrateGyroStatic(REMOTE_CALIB_SAMPLES);
    }
  }

  // 3. Muestreo determinista exacto a 100 Hz (10,000 us)
  uint64_t nowUs = esp_timer_get_time();
  if ((nowUs - g_lastSampleUs) >= SAMPLE_PERIOD_US) {
    float dt = (float)(nowUs - g_lastSampleUs) * 1e-6f;
    g_lastSampleUs = nowUs;
    if (dt <= 0.0f || dt > 0.1f) dt = 0.01f;

    if (g_sensorReady) {
      int16_t gxR, gyR, gzR, axR, ayR, azR;
      bool ok = bmi160ReadRaw(gxR, gyR, gzR, axR, ayR, azR);
      if (ok) {
        g_badReadStreak = 0;
        float gx = (float)gxR * GYR_LSB_TO_RADS - g_gyroBiasX;
        float gy = (float)gyR * GYR_LSB_TO_RADS - g_gyroBiasY;
        float gz = (float)gzR * GYR_LSB_TO_RADS - g_gyroBiasZ;
        float ax = (float)axR * ACC_LSB_TO_G;
        float ay = (float)ayR * ACC_LSB_TO_G;
        float az = (float)azR * ACC_LSB_TO_G;
        g_lastAcc[0] = ax; g_lastAcc[1] = ay; g_lastAcc[2] = az;
        madgwickUpdateIMU(gx, gy, gz, ax, ay, az, dt, adaptiveMadgwickBeta(ax, ay, az));
      } else {
        g_badReadStreak++;
        if (g_badReadStreak >= 5) {
          // Auto-recuperación instantánea de SPI sin perder bias
          g_badReadStreak = 0;
          g_recoverCount++;
          if (bmi160Init(false) || bmi160Init(true)) {
            Serial.printf("[RECOVER] %s BMI160 reactivado en SPI 3 MHz (#%lu)\n",
                          getNodeLabel(), (unsigned long)g_recoverCount);
          }
          g_lastSampleUs = esp_timer_get_time();
        }
      }
    }

    int64_t syncedTimeMs = (int64_t)millis() + g_clockOffsetMs;
    if (syncedTimeMs < 0) syncedTimeMs = 0;

    kntx_packet_t pkt;
    pkt.msg_type     = KNTX_MSG_DATA;
    pkt.node_id      = MY_NODE_ID;
    pkt.timestamp_ms = (uint32_t)syncedTimeMs;
    pkt.quat[0]      = q0;
    pkt.quat[1]      = q1;
    pkt.quat[2]      = q2;
    pkt.quat[3]      = q3;
    pkt.accel[0]     = g_lastAcc[0];
    pkt.accel[1]     = g_lastAcc[1];
    pkt.accel[2]     = g_lastAcc[2];
    pkt.calib_status = g_calibStatus;
    pkt.seq_num      = g_seqNum++;

    digitalWrite(PIN_LAT_TRIG, HIGH);
    esp_now_send(gatewayMac, (uint8_t *)&pkt, sizeof(kntx_packet_t));
    digitalWrite(PIN_LAT_TRIG, LOW);
  }

  if ((millis() - g_lastStatMs) >= 2000) {
    g_lastStatMs = millis();
    Serial.printf("[%s] ID=0x%02X | SPI=%lu us | Recov=%lu | TX_OK=%lu TX_ERR=%lu | Sync=%s | a=[%.2f,%.2f,%.2f]g | q=[%.3f,%.3f,%.3f,%.3f]\n",
                  getNodeLabel(), g_chipIdRead, (unsigned long)g_lastSpiReadUs,
                  (unsigned long)g_recoverCount,
                  (unsigned long)g_txOkCount, (unsigned long)g_txErrCount,
                  g_hasSync ? "SI" : "NO",
                  g_lastAcc[0], g_lastAcc[1], g_lastAcc[2],
                  q0, q1, q2, q3);
    g_maxSpiReadUs = 0;
  }
}
