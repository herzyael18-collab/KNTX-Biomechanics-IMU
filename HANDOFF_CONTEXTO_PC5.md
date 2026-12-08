# Contexto Completo del Proyecto KNTX (Handoff para Nuevo Hilo — PC5)

> **Instrucción para el agente en el nuevo hilo:** Lee este archivo completo antes de responder. Resume todo el contexto del proyecto, decisiones acordadas con el docente, estado del hardware, repositorio y pendientes de **PC5**.

---

## 1. Datos Generales del Curso y Equipo
* **Materia:** 25781 Proyectos VII (Modelo D+i — Ciclo AD26) — Universidad Modelo, Campus Mérida.
* **Docente:** Dr. Rodrigo Daniel Solís Ortega (`rodrigo.solis@modelo.edu.mx`).
* **Equipo (Proyecto 10 — KNTX):**
  * **Yael Alejandro Yah Hernández** (`15234422@modelo.edu.mx`) — Firmware Satélite, Gateway FreeRTOS Dual-Core, pruebas ESP-NOW/SPI.
  * **Jorge Carlos Contreras Rodríguez** (`15233640@modelo.edu.mx`) — Hardware/PCB As-Built, Carcasas 3D PETG, Algoritmos Biomecánicos (Grood & Suntay / Kinovea / Bland-Altman).
* **Repositorio Público GitHub (activo):** `https://github.com/herzyael18-collab/KNTX-Biomechanics-IMU`
  * Ramas: `main`, `feat/hardware-pcb-carcasas`, `feat/firmware-satelite-spi`, `feat/firmware-gateway-freertos`, `feat/software-biomecanica`.
* **Workspace local:** `c:\Proyectos\Proyectos 7\` y `c:\Proyectos\Proyectos 7\KNTX-Biomechanics-IMU\`.

---

## 2. Documentos Oficiales y Entregables Guardados
En `c:\Proyectos\Proyectos 7\`:
* `Guia_Evaluacion_PC3_PC4_PC5_10_IMUs_KNTX.pdf` (**páginas 9–12 contienen TODA la especificación y rúbrica de PC5**).
* `Guia_Personalizada_PC4_10_IMUs.pdf`, `PC4_Dise_o_a_Detalle.pdf`, `01_Tutorial_Git_y_GitHub_Proyectos.pdf`.
* Reportes entregados: `PC0.pdf`, `PC1.pdf`, `PC2.pdf`, `PC3 DISEÑO CONCEPTUAL ITERATIVO.pdf`, `PC4_Diseno_a_Detalle_KNTX_FINAL.docx` (y `KNTX-Biomechanics-IMU\docs\reportes\PC4_Diseno_a_Detalle_KNTX_.pdf`).
* **Video PC4:** `https://youtu.be/6kpxBTlRQXI`.

---

## 3. Alcance Acordado y Arquitectura de Hardware
* **Alcance Semestre 1 (acordado con el profesor):** **1 pierna (3 nodos satélite: Tibia, Fémur, Pie) + 1 Gateway central con sensor lumbar (Espalda baja L4–L5)**.
* **Decisión de Sensores (acordada con el profesor en PC4 → PC5):**
  * Por desabasto y sobrecosto del `BNO085` (~$1,000 MXN/u), se adoptó **Arquitectura Sensorial Híbrida (todos en SPI 3 MHz, 6-DOF sin magnetómetro)**:
    * **Gateway Central:** `ESP32-S3-WROOM-1 N16R8` (MAC real: `E0:72:A1:F4:EB:D8`, puerto típico `COM4` CH343 @ `921,600 bps`) + sensor lumbar (`MPU-6050` en PC4 -> `Bosch BMI160` en PC5).
    * **Nodo 1 (Tibia — Impacto > 3.0 g):** `ESP32-C3 SuperMini` (MAC: `38:44:BE:43:19:14`) + **`Bosch BNO085`** por **SPI 3 MHz** (`GPIO4=SCK, 5=MISO, 6=MOSI, 7=CS, 2=INT, 3=RST`, `PS0/PS1=3.3V`, lectura medida por pin `INT`: `1.37–1.40 ms <= 1.5 ms`).
    * **Nodos 2 y 3 (Fémur y Pie):** En PC4 se validó Nodo 2 con `ESP32 WROOM-32` + `MPU-6050` (Madgwick 6-DOF en CPU a `100.21 Hz`, `0.00 ms` jitter P95, `0.977 °/min` deriva). Para PC5 se migran a **`ESP32-C3` + `Bosch BMI160`** por **SPI 3 MHz** (6-DOF sin magnetómetro, rango ±16 g, `0.9 mA`), montados en **placas preperforadas soldadas compactas** dentro de carcasas 3D PETG (`32.91 cm³ < 40 cm³`, IP54, `< 50 g`).
* **Por qué se descarta el magnetómetro:** En caminadora (PV-08), el motor y chasis metálico distorsionan el rumbo > 30° (`Ceriola et al., 2026`); todos los nodos operan en 6-DOF (criterio `RP-03 < 3 °/min`).

---

## 4. Firmware, Herramientas Python y Evidencias Ya Listas
* **Entorno local listo:** `arduino-cli.exe` (en `C:\Users\yaely\AppData\Local\Programs\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe`), core `esp32:esp32 3.3.8`, librerías `Adafruit BNO08x`, `Adafruit MPU6050`, `Python 3.14` con `pyserial`, `numpy`, `pandas`, `matplotlib`, `scipy`, `python-docx`.
* **Firmware en `firmware/`:**
  * `common/kntx_protocol.h` (trama binaria `kntx_packet_t` de 36 B, `kntx_sync_t` de 10 B, álgebra de cuaterniones).
  * `gateway/gateway_s3_freertos/gateway_s3_freertos.ino` (Dual-Core FreeRTOS: Core 0 `g_rxQueue` 1,000 espacios + Sync SNTP cada 1,000 ms; Core 1 Failsafe `350 ms` con `int32_t`, ángulo articular **con signo** por descomposición Twist `2*atan2(q_axis, w)`, BLE 5.0 y `g_csvQueue` por USB a `921,600 bps`).
  * `satelite/nodo1_c3_bno085/nodo1_c3_bno085.ino` (SPI 3 MHz guiado por `INT`).
  * `satelite/nodo2_esp32_mpu6050/nodo2_esp32_mpu6050.ino` (Madgwick 6-DOF @ 100 Hz).
* **Software Python en `software/`:**
  * `capture/kntx_live_dashboard.py` (y acceso directo `INICIAR_DASHBOARD_KNTX.bat`): HMI en vivo con gráfica ±180°, aceleración `> 3.0 g`, LEDs Online/Failsafe, tara `'c'` y grabación `.CSV`.
  * `capture/kntx_serial_logger.py` y `kntx_serial_monitor.py` (con pulso limpio `DTR=False, RTS=True->False` para CH343).
  * `analysis/kntx_biomechanics_analysis.py` (Grood & Suntay, detección *foot-strike* > 3.0 g, Spline 101 pts, Bland-Altman, deriva yaw, jitter).
* **Datos crudos validados en `docs/evidencias/` (48,670 muestras):** `evidencia_antes_uart115200.csv`, `pv01_pv03_pv06_reposo_60s.csv`, `pv07_gimballock_failsafe_oficial.csv`, `kntx_live_20261124_114104.csv`, `kntx_live_20261124_115539.csv`.

---

## 5. Qué Falta para Entregar **PC5** (Guía págs. 9–12)
1. **Hardware final:** Portar firmware SPI 3 MHz para los **`Bosch BMI160`** en `ESP32-C3` (Fémur, Pie) y `ESP32-S3` (Lumbar), soldar en placas preperforadas con LiPo + `DW01+FS8205A` e integrar en carcasas PETG + bandas elásticas (`colocación < 5 min`).
2. **Pruebas faltantes del Plan de Validación (`PC2`):**
   * Osciloscopio en vivo (`SPI 3 MHz` flancos `< 50 ns`, latencia aire `< 2 ms` `GPIO10->GPIO4`) y pruebas de batería/temperatura (`> 3 h`, `< 40 °C`, cortes `4.2V/2.5V`), `IP54` y `10–15` lavados de bandas.
   * **PV-08 y PV-09 (Caminadora + Kinovea):** 8–10 corredores a `10–12 km/h`, `≥ 100` ciclos sincronizados con video `120/240 fps` en **Kinovea**, gráficas **Bland-Altman** (rodilla `≤ ±5°`), *foot-strike* `≤ 8.3 ms`, banda normativa `media ± 1 DE`, repetibilidad `ICC > 0.85` (3 recolocaciones) y cuestionario `SUS > 75`.
3. **Reporte PC5 y Auditoría Presencial:** Matriz de Cumplimiento Final (8 filas), Expediente de Desviaciones de Integración (10%), Cierre Presupuestal (5%), Gantt final 100% + GitHub con manual de uso/mantenimiento (5%) y preparación para el **Ensayo de Validación Crítica Presencial (20%)**.
