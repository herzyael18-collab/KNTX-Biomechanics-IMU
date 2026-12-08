#!/usr/bin/env python3
"""
kntx_athlete_app.py
Servidor local de ultra-baja latencia (Serial 921,600 bps -> SSE 50 FPS) para
KNTX Biomechanics Athlete Studio (Interfaz Liquid Glass con avatar anatómico articulado).

Características:
  - Cero dependencias externas aparte de `pyserial` (usa `http.server` nativo de Python).
  - Lee simultáneamente los 4 nodos KNTX (0=Lumbar, 1=Tibia, 2=Fémur, 3=Pie) a 100 Hz desde el Gateway ESP32-S3.
  - Calcula orientación calibrada por segmento (cuaternión relativo respecto a postura neutral `q_calib`)
    para animar en tiempo real Pelvis/Lumbar, Muslo (Fémur), Pierna (Tibia) y Pie sin Gimbal Lock.
  - Calcula KPIs deportivos en vivo: ROM de rodilla, pico de impacto tibial (g), conteo de zancadas
    y cadencia (SPM) mediante detección de foot-strike (> 3.0 g con ventana refractaria de 250 ms).
  - Incluye modo Simulador Biomecánico de Marcha/Carrera para demostraciones sin hardware conectado.
  - Grabación oficial CSV de 12 columnas (RF-08 + Tobillo) en `docs/evidencias/`.
  - Abre automáticamente una ventana nativa estilo App (`msedge --app=...`).
"""

import argparse
import asyncio
import collections
import csv
import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.parse
import webbrowser

import serial
import serial.tools.list_ports

try:
    from bleak import BleakClient, BleakScanner
    HAS_BLEAK = True
except ImportError:
    HAS_BLEAK = False

KNTX_BLE_NAME     = "KNTX_Gateway_S3"
KNTX_BLE_SVC_UUID = "12345678-1234-5678-1234-56789abcdef0"
KNTX_BLE_TX_UUID  = "12345678-1234-5678-1234-56789abcdef1"
KNTX_BLE_CMD_UUID = "12345678-1234-5678-1234-56789abcdef2"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(BASE_DIR, "..", ".."))
UI_DIR = os.path.join(BASE_DIR, "ui")
EVID_DIR = os.path.join(REPO_ROOT, "docs", "evidencias")

CSV_HEADER = [
    "Timestamp_ms", "Node_ID",
    "Quat_W", "Quat_X", "Quat_Y", "Quat_Z",
    "Accel_X", "Accel_Y", "Accel_Z",
    "Calib_Status", "Knee_Deg", "Ankle_Deg"
]


# ============================================================================
# ÁLGEBRA DE CUATERNIONES DE HAMILTON (SIN GIMBAL LOCK)
# ============================================================================

def quat_norm(q):
    w, x, y, z = q
    n = math.sqrt(w * w + x * x + y * y + z * z)
    if n > 1e-7:
        inv = 1.0 / n
        return (w * inv, x * inv, y * inv, z * inv)
    return (1.0, 0.0, 0.0, 0.0)


def quat_conj(q):
    return (q[0], -q[1], -q[2], -q[3])


def quat_mul(a, b):
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return (
        aw * bw - ax * bx - ay * by - az * bz,
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
    )


def quat_signed_twist_deg(q, axis_idx):
    qn = quat_norm(q)
    w, x, y, z = qn
    if w < 0.0:
        w, x, y, z = -w, -x, -y, -z
    comp = x if axis_idx == 0 else (y if axis_idx == 1 else z)
    return 2.0 * math.atan2(comp, w) * (180.0 / math.pi)


# ============================================================================
# MOTOR DE ESTADO EN TIEMPO REAL KNTX
# ============================================================================

class KntxEngine:
    def __init__(self, default_port="COM4", baud=921600):
        self.lock = threading.Lock()
        self.port = default_port
        self.baud = baud
        self.ser = None
        self.connected = False
        self.sim_mode = False
        self.sim_speed = 1.0  # 1.0 = trote ligero, 1.6 = carrera

        self.flex_axis = "z"  # 'x', 'y', 'z'
        self.axis_idx = 2

        # Calibración neutral por nodo (conjugado de postura cero)
        self.q_calib_conj = {
            0: (1.0, 0.0, 0.0, 0.0),
            1: (1.0, 0.0, 0.0, 0.0),
            2: (1.0, 0.0, 0.0, 0.0),
            3: (1.0, 0.0, 0.0, 0.0),
        }
        self.raw_quat = {
            0: (1.0, 0.0, 0.0, 0.0),
            1: (1.0, 0.0, 0.0, 0.0),
            2: (1.0, 0.0, 0.0, 0.0),
            3: (1.0, 0.0, 0.0, 0.0),
        }
        self.seg_deg = {0: 0.0, 1: 0.0, 2: 0.0, 3: 0.0}
        self.accel_g = {0: 1.0, 1: 1.0, 2: 1.0, 3: 1.0}
        self.calib_status = {0: 0, 1: 0, 2: 0, 3: 0}
        self.last_seen = {0: 0.0, 1: 0.0, 2: 0.0, 3: 0.0}
        self.pkt_times = {
            0: collections.deque(maxlen=220),
            1: collections.deque(maxlen=220),
            2: collections.deque(maxlen=220),
            3: collections.deque(maxlen=220),
        }

        # Cinemática articular y KPIs del atleta
        self.knee_deg = 0.0
        self.ankle_deg = 0.0
        self.hip_deg = 0.0
        self.pelvis_deg = 0.0
        self.tibia_accel_g = 1.0

        self.rom_knee_min = 0.0
        self.rom_knee_max = 0.0
        self.peak_impact_g = 1.0
        self.step_count = 0
        self.step_times = collections.deque(maxlen=20)
        self.last_strike_ts = 0.0
        self.last_strike_event_ts = 0.0
        self.dyn_base_g = 1.0
        self.swing_min_deg = 0.0
        self.swing_max_deg = 0.0
        self.high_impacts_3g = 0
        self.last_impact3g_ts = 0.0
        self.ble_node_hz = {0: 0, 1: 0, 2: 0, 3: 0}
        self.ble_steps_seen = 0

        # Base sagital Seel-2014 por nodo (gravedad en N-Pose + eje bisagra) para modo USB
        self.e_up = {k: None for k in (0, 1, 2, 3)}
        self.e_fwd = {k: None for k in (0, 1, 2, 3)}
        self._reanchor_at = 0.0

        # Salud FreeRTOS y eventos
        self.queue_free = 1000
        self.overflows = 0
        self.max_jitter_ms = 0
        self.total_rx = 0
        self.ble_status = "ADVERTISING"
        self.events = collections.deque(maxlen=40)

        # Grabación CSV
        self.recording = False
        self.csv_file = None
        self.csv_writer = None
        self.csv_filename = ""
        self.csv_rows = 0
        self.rec_start_ts = 0.0

        self._stop_serial = False
        self._serial_thread = None
        self._ble_mode = False
        self._ble_thread = None
        self._ble_cmd_queue = collections.deque()
        self._sim_thread = threading.Thread(target=self._sim_loop, daemon=True)
        self._sim_thread.start()

        self.add_event("KNTX Athlete Studio listo. Selecciona puerto o BLE y presiona CONECTAR.", "info")

    def add_event(self, text, level="info"):
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        with self.lock:
            self.events.appendleft({"ts": ts, "text": text, "level": level})

    def list_ports(self):
        ports = []
        if HAS_BLEAK:
            ports.append({"device": "BLE", "desc": "Inalámbrico BLE 5.0 (KNTX_Gateway_S3 batería)"})
        for p in serial.tools.list_ports.comports():
            ports.append({"device": p.device, "desc": p.description})
        if not any(p["device"] == self.port for p in ports):
            ports.insert(0, {"device": self.port, "desc": "Puerto configurado"})
        return ports

    def connect(self, port=None, baud=None):
        self.disconnect()
        if port:
            self.port = port.strip()
        if baud:
            self.baud = int(baud)

        if self.port.upper() == "BLE":
            if not HAS_BLEAK:
                msg = "Falta la librería 'bleak' (pip install bleak)."
                self.add_event(msg, "fail")
                return False, msg
            with self.lock:
                self._ble_mode = True
                self._stop_serial = False
                self.connected = True
                self.sim_mode = False
                self._ble_cmd_queue.clear()
            self._ble_thread = threading.Thread(target=self._ble_thread_entry, daemon=True)
            self._ble_thread.start()
            self.add_event("Buscando KNTX_Gateway_S3 por Bluetooth LE (sin cables)...", "info")
            return True, "Conectando vía BLE..."

        try:
            ser = serial.Serial()
            ser.port = self.port
            ser.baudrate = self.baud
            ser.timeout = 0.15
            ser.dtr = False
            ser.rts = False
            ser.open()
            # Pulso limpio en CH343 sin entrar a bootloader
            ser.setDTR(False)
            ser.setRTS(True)
            time.sleep(0.08)
            ser.setRTS(False)

            with self.lock:
                self.ser = ser
                self._ble_mode = False
                self.connected = True
                self.sim_mode = False
                self._stop_serial = False

            self._serial_thread = threading.Thread(target=self._serial_loop, daemon=True)
            self._serial_thread.start()
            self.add_event(f"Conectado en vivo a Gateway KNTX en {self.port} ({self.baud} bps).", "ok")
            return True, f"Conectado a {self.port}"
        except Exception as exc:
            self.add_event(f"No se pudo abrir {self.port}: {exc}", "fail")
            return False, str(exc)

    def disconnect(self):
        with self.lock:
            self._stop_serial = True
            self._ble_mode = False
            self.connected = False
            ser = self.ser
            self.ser = None
        if self.recording:
            self.stop_recording()
        if ser:
            try:
                ser.close()
            except Exception:
                pass
            self.add_event("Conexión serial cerrada.", "info")

    def tare(self):
        with self.lock:
            ser = self.ser if self.connected else None
            is_ble = self._ble_mode and self.connected
            for nid in (0, 1, 2, 3):
                self.q_calib_conj[nid] = quat_conj(quat_norm(self.raw_quat[nid]))
                self.seg_deg[nid] = 0.0
                self._anchor_node(nid)
            self._reanchor_at = time.time() + 1.7
            self.knee_deg = 0.0
            self.ankle_deg = 0.0
            self.hip_deg = 0.0
            self.pelvis_deg = 0.0
            self.rom_knee_min = 0.0
            self.rom_knee_max = 0.0
            self.peak_impact_g = 1.0
            if is_ble:
                self._ble_cmd_queue.append(b"c")
        if ser:
            try:
                ser.write(b"c")
            except Exception as exc:
                self.add_event(f"Error enviando tara al Gateway: {exc}", "fail")
                return False
        self.add_event("Postura neutral 0° calibrada (Pelvis, Fémur, Tibia y Pie alineados).", "ok")
        return True

    def _ble_thread_entry(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(self._ble_async_loop())
        finally:
            loop.close()

    async def _ble_async_loop(self):
        first_ble_pkt = True

        def on_notify(_sender, data: bytearray):
            nonlocal first_ble_pkt
            try:
                txt = data.decode("utf-8", errors="ignore").strip()
                parts = txt.split(",")
                if len(parts) < 7:
                    return
                _ms = int(parts[0])
                mask = int(parts[1])
                knee = float(parts[2])
                ankle = float(parts[3])
                hip = float(parts[4])
                pelvis = float(parts[5])
                tibia_g = float(parts[6])
                tibia_deg = float(parts[7]) if len(parts) >= 8 else 0.0
                pie_deg = float(parts[8]) if len(parts) >= 9 else 0.0
                gw_steps = int(parts[9]) if len(parts) >= 10 else None
                hzs = [int(parts[10 + i]) for i in range(4)] if len(parts) >= 14 else None
            except Exception:
                return

            now = time.time()
            with self.lock:
                self.knee_deg = knee
                self.ankle_deg = ankle
                self.hip_deg = hip
                self.pelvis_deg = pelvis
                self.tibia_accel_g = tibia_g
                self.seg_deg[0] = pelvis
                self.seg_deg[1] = tibia_deg
                self.seg_deg[2] = hip
                self.seg_deg[3] = pie_deg
                for nid in (0, 1, 2, 3):
                    if mask & (1 << nid):
                        self.last_seen[nid] = now
                        self.calib_status[nid] = 3
                        if hzs is not None:
                            self.ble_node_hz[nid] = hzs[nid]
                        else:
                            self.pkt_times[nid].append(now)
                        if nid == 1:
                            self.accel_g[1] = tibia_g
                self.ble_status = "CONNECTED"
                self.total_rx += 1
                if gw_steps is not None:
                    if first_ble_pkt:
                        self.ble_steps_seen = gw_steps
                        first_ble_pkt = False
                    elif gw_steps > self.ble_steps_seen:
                        self.step_count += (gw_steps - self.ble_steps_seen)
                        self.step_times.append(now)
                        self.last_strike_event_ts = now
                    self.ble_steps_seen = gw_steps
                self._register_impact_and_rom(now, knee, tibia_g, detect_steps=(gw_steps is None))
                if self.recording and self.csv_writer:
                    self.csv_writer.writerow([_ms, 1, "1.00000", "0.00000", "0.00000", "0.00000",
                                              "0.0000", "0.0000", f"{tibia_g:.4f}", 3,
                                              f"{knee:.2f}", f"{ankle:.2f}"])
                    self.csv_rows += 1

        def match_kntx(device, adv):
            if (device.name or adv.local_name or "") == KNTX_BLE_NAME:
                return True
            if device.address.upper() == "E0:72:A1:F4:EB:D9":
                return True
            return KNTX_BLE_SVC_UUID in [u.lower() for u in (adv.service_uuids or [])]

        while not self._stop_serial and self._ble_mode:
            try:
                found = await BleakScanner.discover(timeout=3.5, return_adv=True)
                dev = None
                for _addr, (d, adv) in found.items():
                    if match_kntx(d, adv):
                        dev = d
                        break
                if dev is None:
                    self.add_event("Esperando señal BLE de KNTX_Gateway_S3 (enciende switch S3)...", "info")
                    await asyncio.sleep(0.5)
                    continue
                async with BleakClient(
                    dev,
                    timeout=10.0,
                    winrt={"use_cached_services": False},
                ) as client:
                    first_ble_pkt = True
                    self.add_event(f"Conectado SIN CABLES por BLE 5.0 a {KNTX_BLE_NAME} ({dev.address}).", "ok")
                    await client.start_notify(KNTX_BLE_TX_UUID, on_notify)
                    while client.is_connected and not self._stop_serial and self._ble_mode:
                        if self._ble_cmd_queue:
                            cmd = self._ble_cmd_queue.popleft()
                            try:
                                await client.write_gatt_char(KNTX_BLE_CMD_UUID, cmd, response=False)
                            except Exception as exc:
                                self.add_event(f"Error enviando comando BLE: {exc}", "fail")
                        await asyncio.sleep(0.05)
                    try:
                        await client.stop_notify(KNTX_BLE_TX_UUID)
                    except Exception:
                        pass
                if not self._stop_serial and self._ble_mode:
                    self.add_event("Enlace BLE perdido; reconectando automáticamente...", "fail")
            except Exception as exc:
                if not self._stop_serial and self._ble_mode:
                    self.add_event(f"Reintentando BLE ({exc})...", "info")
                    await asyncio.sleep(2.0)

    def reset_metrics(self):
        with self.lock:
            self.rom_knee_min = self.knee_deg
            self.rom_knee_max = self.knee_deg
            self.peak_impact_g = 1.0
            self.step_count = 0
            self.high_impacts_3g = 0
            self.ble_steps_seen = 0
            self.step_times.clear()
            ser = self.ser if self.connected else None
            if self._ble_mode and self.connected:
                self._ble_cmd_queue.append(b"0")
        if ser:
            try:
                ser.write(b"0")
            except Exception:
                pass
        self.add_event("Métricas deportivas de la sesión reiniciadas.", "info")

    def set_axis(self, axis_char):
        ax = axis_char.lower().strip()
        if ax not in ("x", "y", "z"):
            return False
        with self.lock:
            self.flex_axis = ax
            self.axis_idx = {"x": 0, "y": 1, "z": 2}[ax]
            ser = self.ser if self.connected else None
        if ser:
            try:
                ser.write(ax.encode("ascii"))
            except Exception:
                pass
        self.add_event(f"Plano articular principal ajustado al eje {ax.upper()}.", "info")
        return True

    def set_sim(self, enabled, speed=1.0):
        with self.lock:
            if enabled and self.connected:
                pass
            self.sim_mode = bool(enabled)
            self.sim_speed = max(0.4, min(2.5, float(speed)))
        if enabled:
            self.add_event("Modo Simulador Biomecánico activado (ciclo de carrera en vivo).", "info")
        else:
            self.add_event("Modo Simulador desactivado.", "info")

    def start_recording(self):
        if self.recording:
            return True, self.csv_filename
        os.makedirs(EVID_DIR, exist_ok=True)
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        fname = f"kntx_sesion_{stamp}.csv"
        fpath = os.path.join(EVID_DIR, fname)
        f = open(fpath, "w", newline="", encoding="utf-8")
        w = csv.writer(f)
        w.writerow(CSV_HEADER)
        with self.lock:
            self.csv_file = f
            self.csv_writer = w
            self.csv_filename = fname
            self.csv_rows = 0
            self.rec_start_ts = time.time()
            self.recording = True
        self.add_event(f"Grabando sesión biomecánica en docs/evidencias/{fname}", "ok")
        return True, fname

    def stop_recording(self):
        with self.lock:
            if not self.recording:
                return False, "", 0
            self.recording = False
            f = self.csv_file
            fname = self.csv_filename
            rows = self.csv_rows
            self.csv_file = None
            self.csv_writer = None
        if f:
            try:
                f.close()
            except Exception:
                pass
        self.add_event(f"Sesión guardada: {fname} ({rows} muestras registradas).", "ok")
        return True, fname, rows

    def _register_impact_and_rom(self, now, knee, tibia_g, detect_steps=True):
        if knee < self.rom_knee_min:
            self.rom_knee_min = knee
        if knee > self.rom_knee_max:
            self.rom_knee_max = knee
        if tibia_g > self.peak_impact_g:
            self.peak_impact_g = tibia_g
        if tibia_g >= 3.0 and (now - self.last_impact3g_ts) > 0.26:
            self.last_impact3g_ts = now
            self.high_impacts_3g += 1
            self.last_strike_event_ts = now
        if not detect_steps:
            return

        # Detector de pasos unilateral (1 pierna): evita doble conteo talón + despegue (~480 ms)
        self.dyn_base_g = 0.98 * self.dyn_base_g + 0.02 * tibia_g
        if knee < self.swing_min_deg:
            self.swing_min_deg = knee
        if knee > self.swing_max_deg:
            self.swing_max_deg = knee
        swing_span = self.swing_max_deg - self.swing_min_deg
        run_strike = (tibia_g >= 2.25 and swing_span >= 14.0)
        walk_strike = (tibia_g >= 1.38 and (tibia_g - self.dyn_base_g) >= 0.28 and swing_span >= 18.0)
        min_gap = 0.52 if run_strike else 0.72
        if (now - self.last_strike_ts) >= min_gap and (run_strike or walk_strike):
            self.last_strike_ts = now
            self.last_strike_event_ts = now
            self.step_count += 1
            self.step_times.append(now)
            self.swing_min_deg = knee
            self.swing_max_deg = knee

    # ---------- Base sagital Seel-2014 (modo USB, idéntica al Gateway) ----------
    DEFAULT_HINGE = {0: (0.0, 0.0, -1.0), 1: (0.0, 0.0, -1.0), 2: (0.0, 0.0, -1.0), 3: (-1.0, 0.0, 0.0)}

    @staticmethod
    def _gravity_local(q):
        w, x, y, z = quat_norm(q)
        g = (2.0 * (x * z - w * y), 2.0 * (y * z + w * x), w * w - x * x - y * y + z * z)
        n = math.sqrt(g[0] ** 2 + g[1] ** 2 + g[2] ** 2) or 1.0
        return (g[0] / n, g[1] / n, g[2] / n)

    def _anchor_node(self, nid):
        e_up = self._gravity_local(self.raw_quat[nid])
        h = self.DEFAULT_HINGE[nid]
        d = h[0] * e_up[0] + h[1] * e_up[1] + h[2] * e_up[2]
        u = (h[0] - d * e_up[0], h[1] - d * e_up[1], h[2] - d * e_up[2])
        un = math.sqrt(u[0] ** 2 + u[1] ** 2 + u[2] ** 2)
        if un < 1e-4:
            u = (1.0, 0.0, 0.0) if abs(e_up[0]) < 0.8 else (0.0, 1.0, 0.0)
            d2 = u[0] * e_up[0] + u[1] * e_up[1] + u[2] * e_up[2]
            u = (u[0] - d2 * e_up[0], u[1] - d2 * e_up[1], u[2] - d2 * e_up[2])
            un = math.sqrt(u[0] ** 2 + u[1] ** 2 + u[2] ** 2) or 1.0
        u = (u[0] / un, u[1] / un, u[2] / un)
        f = (u[1] * e_up[2] - u[2] * e_up[1], u[2] * e_up[0] - u[0] * e_up[2], u[0] * e_up[1] - u[1] * e_up[0])
        fn = math.sqrt(f[0] ** 2 + f[1] ** 2 + f[2] ** 2) or 1.0
        self.e_up[nid] = e_up
        self.e_fwd[nid] = (f[0] / fn, f[1] / fn, f[2] / fn)

    def _sagittal_deg(self, nid, q):
        if self.e_up[nid] is None:
            self._anchor_node(nid)
        g = self._gravity_local(q)
        eu, ef = self.e_up[nid], self.e_fwd[nid]
        s = g[0] * ef[0] + g[1] * ef[1] + g[2] * ef[2]
        c = g[0] * eu[0] + g[1] * eu[1] + g[2] * eu[2]
        return math.degrees(math.atan2(s, c))

    def _parse_health_line(self, line):
        # Ejemplo: # [SALUD KNTX] Cola=1000/1000 | Overflows=0 | TotalRX=16657 | MaxJitter=8 ms | Mask=0x0F | ... | BLE=ADVERTISING
        with self.lock:
            for part in line.split("|"):
                p = part.strip()
                if "Cola=" in p:
                    try:
                        self.queue_free = int(p.split("Cola=")[1].split("/")[0])
                    except Exception:
                        pass
                elif p.startswith("Overflows="):
                    try:
                        self.overflows = int(p.split("=")[1])
                    except Exception:
                        pass
                elif p.startswith("TotalRX="):
                    try:
                        self.total_rx = int(p.split("=")[1])
                    except Exception:
                        pass
                elif p.startswith("MaxJitter="):
                    try:
                        self.max_jitter_ms = int(p.split("=")[1].split()[0])
                    except Exception:
                        pass
                elif p.startswith("BLE="):
                    self.ble_status = p.split("=")[1].strip()

    def _serial_loop(self):
        first_auto_tare_done = False
        connect_t0 = time.time()

        while not self._stop_serial:
            ser = self.ser
            if not ser:
                break
            try:
                raw_bytes = ser.readline()
                if not raw_bytes:
                    continue
                line = raw_bytes.decode("utf-8", errors="ignore").strip()
                if not line:
                    continue
            except Exception as exc:
                auto_ble = False
                with self.lock:
                    try:
                        ser.close()
                    except Exception:
                        pass
                    self.ser = None
                    if not self._stop_serial and HAS_BLEAK:
                        self.port = "BLE"
                        self._ble_mode = True
                        self.connected = True
                        auto_ble = True
                    else:
                        self.connected = False
                if auto_ble:
                    self.add_event("USB desconectado -> cambiando automáticamente a Bluetooth LE 5.0 (modo batería)...", "info")
                    self._ble_thread = threading.Thread(target=self._ble_thread_entry, daemon=True)
                    self._ble_thread.start()
                elif not self._stop_serial:
                    self.add_event(f"Desconexión del puerto serial: {exc}", "fail")
                break

            now = time.time()
            if line.startswith("#"):
                if "SALUD KNTX" in line:
                    self._parse_health_line(line)
                elif "FAILSAFE" in line:
                    self.add_event(line.replace("# ", ""), "fail")
                elif "CALIB" in line or "[OK]" in line or "[EJE]" in line:
                    self.add_event(line.replace("# ", ""), "ok")
                continue

            if line.startswith("Timestamp_ms"):
                continue

            parts = line.split(",")
            if len(parts) < 11:
                continue

            try:
                nid = int(parts[1])
                qw, qx, qy, qz = float(parts[2]), float(parts[3]), float(parts[4]), float(parts[5])
                ax, ay, az = float(parts[6]), float(parts[7]), float(parts[8])
                cal = int(parts[9])
                gw_knee = float(parts[10])
                gw_ankle = float(parts[11]) if len(parts) >= 12 else 0.0
            except ValueError:
                continue

            if nid not in (0, 1, 2, 3):
                continue

            amag = math.sqrt(ax * ax + ay * ay + az * az)

            with self.lock:
                self.raw_quat[nid] = (qw, qx, qy, qz)
                if self._reanchor_at and now >= self._reanchor_at:
                    self._reanchor_at = 0.0
                    for k in (0, 1, 2, 3):
                        if (now - self.last_seen[k]) < 0.8:
                            self._anchor_node(k)
                self.seg_deg[nid] = self._sagittal_deg(nid, (qw, qx, qy, qz))
                self.accel_g[nid] = amag
                self.calib_status[nid] = cal
                self.last_seen[nid] = now
                self.pkt_times[nid].append(now)

                # Actualizar ángulos cinemáticos
                self.pelvis_deg = self.seg_deg[0]
                femur_on = (now - self.last_seen[2]) < 0.6
                tibia_on = (now - self.last_seen[1]) < 0.6
                pie_on = (now - self.last_seen[3]) < 0.6

                self.hip_deg = self.seg_deg[2] if femur_on else 0.0

                if abs(gw_knee) <= 185.0:
                    self.knee_deg = gw_knee
                if pie_on and abs(gw_ankle) <= 185.0:
                    self.ankle_deg = gw_ankle
                elif not pie_on:
                    self.ankle_deg = 0.0

                if nid == 1:
                    self.tibia_accel_g = amag
                    self._register_impact_and_rom(now, self.knee_deg, amag)

                if self.recording and self.csv_writer:
                    row = parts[:12] if len(parts) >= 12 else (parts[:11] + ["0.00"])
                    self.csv_writer.writerow(row)
                    self.csv_rows += 1

            # Auto-sincronizar q_calib local 1.5 s después de conectar si aún no se ha tarado
            if not first_auto_tare_done and (now - connect_t0) > 1.5:
                first_auto_tare_done = True
                with self.lock:
                    for k in (0, 1, 2, 3):
                        if (now - self.last_seen[k]) < 0.8:
                            self.q_calib_conj[k] = quat_conj(quat_norm(self.raw_quat[k]))
                            self._anchor_node(k)

    def _sim_loop(self):
        t_prev = time.time()
        phase = 0.0
        while True:
            time.sleep(0.02)  # 50 Hz
            now = time.time()
            dt = now - t_prev
            t_prev = now

            with self.lock:
                if not self.sim_mode or self.connected:
                    continue

                # Ciclo biomecánico realista de carrera (Winter / Novacheck):
                # 0.0 = Contacto inicial (Foot-strike), 0..0.38 = Apoyo, 0.38..1.0 = Oscilación
                freq_hz = 1.35 * self.sim_speed  # ~1.35 zancadas/s = ~162 pasos/min (o zancadas unilateral)
                prev_phase = phase
                phase = (phase + dt * freq_hz) % 1.0
                theta = 2.0 * math.pi * phase

                # Pelvis / Lumbar: leve inclinación anterior ~6° + oscilación ±2.5°
                pelvis = 6.0 + 2.5 * math.sin(2.0 * theta)

                # Cadera (Fémur): +32° flexión en contacto inicial/oscilación tardía, -14° extensión en despegue
                hip = 10.0 + 24.0 * math.cos(theta - 0.35) + 5.0 * math.cos(2.0 * theta)

                # Rodilla (siempre flexión positiva: ~16° en apoyo -> 42° amortiguación -> 12° despegue -> 98° pico swing!)
                stance_bump = 28.0 * math.exp(-((phase - 0.16) / 0.09) ** 2)
                swing_peak = 88.0 * math.exp(-((phase - 0.68) / 0.16) ** 2)
                knee = 10.0 + stance_bump + swing_peak

                # Tobillo (+ = dorsiflexión, - = flexión plantar en despegue -22°)
                push_off = -26.0 * math.exp(-((phase - 0.36) / 0.08) ** 2)
                dorsi_mid = 12.0 * math.exp(-((phase - 0.20) / 0.09) ** 2)
                swing_clear = 8.0 * math.exp(-((phase - 0.72) / 0.18) ** 2)
                ankle = dorsi_mid + push_off + swing_clear

                # Impacto tibial en contacto inicial (phase ~ 0.03)
                strike_spike = 3.1 * math.exp(-((phase - 0.04) / 0.028) ** 2)
                tibia_g = 1.0 + 0.35 * abs(math.sin(theta)) + strike_spike

                self.pelvis_deg = pelvis
                self.hip_deg = hip
                self.knee_deg = knee
                self.ankle_deg = ankle
                # En vista sagital: tibia se inclina hacia atrás respecto al muslo por la flexión de rodilla
                self.seg_deg[0] = pelvis
                self.seg_deg[2] = hip
                self.seg_deg[1] = hip - knee
                self.seg_deg[3] = (hip - knee) + ankle
                self.tibia_accel_g = tibia_g

                for nid in (0, 1, 2, 3):
                    self.last_seen[nid] = now
                    self.calib_status[nid] = 3
                    self.pkt_times[nid].append(now)
                    self.pkt_times[nid].append(now)  # Simular ~100 Hz

                if prev_phase > phase:
                    # Cruce por 0 -> Foot strike
                    pass
                self._register_impact_and_rom(now, knee, tibia_g)

    def snapshot(self):
        now = time.time()
        with self.lock:
            nodes = {}
            for nid in (0, 1, 2, 3):
                age = now - self.last_seen[nid] if self.last_seen[nid] > 0 else 999.0
                online = age < 0.65
                dq = self.pkt_times[nid]
                if self._ble_mode and self.connected:
                    hz = self.ble_node_hz.get(nid, 0) if online else 0
                else:
                    hz = int(round(sum(1 for t in dq if (now - t) <= 2.0) / 2.0))
                nodes[str(nid)] = {
                    "online": online,
                    "hz": hz,
                    "calib": self.calib_status[nid] if online else 0,
                    "seg_deg": round(self.seg_deg[nid], 2),
                    "accel_g": round(self.accel_g[nid], 2),
                }

            # Calcular cadencia en vivo (zancadas de esta pierna x 2 = pasos totales por minuto)
            recent_steps = [t for t in self.step_times if (now - t) <= 12.0]
            cadence_spm = 0
            if len(recent_steps) >= 2:
                avg_stride_s = (recent_steps[-1] - recent_steps[0]) / (len(recent_steps) - 1)
                if 0.40 <= avg_stride_s <= 2.2:
                    # Un sensor tibial unilateral cuenta cada zancada (1 zancada = 2 pasos)
                    cadence_spm = int(round(120.0 / avg_stride_s))

            rec_elapsed = round(now - self.rec_start_ts, 1) if self.recording else 0.0

            return {
                "ts": round(now, 3),
                "connected": self.connected,
                "sim_mode": self.sim_mode,
                "port": self.port,
                "axis": self.flex_axis,
                "kinematics": {
                    "pelvis_deg": round(self.pelvis_deg, 2),
                    "hip_deg": round(self.hip_deg, 2),
                    "knee_deg": round(self.knee_deg, 2),
                    "ankle_deg": round(self.ankle_deg, 2),
                    "tibia_deg": round(self.seg_deg[1], 2),
                    "foot_deg": round(self.seg_deg[3], 2),
                    "tibia_g": round(self.tibia_accel_g, 2),
                    "strike_age_ms": int((now - self.last_strike_event_ts) * 1000) if self.last_strike_event_ts > 0 else 9999,
                },
                "kpis": {
                    "rom_min": round(self.rom_knee_min, 1),
                    "rom_max": round(self.rom_knee_max, 1),
                    "rom_span": round(self.rom_knee_max - self.rom_knee_min, 1),
                    "peak_g": round(self.peak_impact_g, 2),
                    "steps": self.step_count,
                    "impacts_3g": self.high_impacts_3g,
                    "cadence": cadence_spm,
                },
                "nodes": nodes,
                "health": {
                    "queue_free": self.queue_free,
                    "overflows": self.overflows,
                    "max_jitter_ms": self.max_jitter_ms,
                    "total_rx": self.total_rx,
                    "ble": self.ble_status,
                },
                "recording": {
                    "active": self.recording,
                    "filename": self.csv_filename,
                    "rows": self.csv_rows,
                    "elapsed_s": rec_elapsed,
                },
                "events": list(self.events)[:12],
            }


ENGINE: KntxEngine = None


# ============================================================================
# SERVIDOR HTTP + SERVER-SENT EVENTS (SSE 50 FPS)
# ============================================================================

class KntxHttpHandler(BaseHTTPRequestHandler):
    def setup(self):
        try:
            self.request.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        except Exception:
            pass
        super().setup()
    def log_message(self, fmt, *args):
        # Silenciar logs repetitivos por consola
        pass

    def _send_json(self, payload, status=HTTPStatus.OK):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8", errors="ignore")
        try:
            return json.loads(raw)
        except Exception:
            return {}

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path in ("/", "/index.html"):
            index_path = os.path.join(UI_DIR, "index.html")
            with open(index_path, "rb") as f:
                data = f.read()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
            return

        if path == "/api/ports":
            self._send_json({"ports": ENGINE.list_ports(), "current": ENGINE.port})
            return

        if path == "/api/state":
            self._send_json(ENGINE.snapshot())
            return

        if path == "/api/stream":
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "keep-alive")
            self.end_headers()
            try:
                frame = 0
                while True:
                    full = ENGINE.snapshot()
                    if frame % 10 != 0:
                        full["events"] = []
                    snap = json.dumps(full, ensure_ascii=False, separators=(",", ":"))
                    frame += 1
                    self.wfile.write(f"data: {snap}\n\n".encode("utf-8"))
                    self.wfile.flush()
                    time.sleep(0.020)  # 50 FPS estable
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass
            except Exception:
                pass
            return

        self.send_error(HTTPStatus.NOT_FOUND, "Not found")

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        body = self._read_json_body()

        if path == "/api/connect":
            if ENGINE.connected:
                ENGINE.disconnect()
                self._send_json({"ok": True, "connected": False})
            else:
                ok, msg = ENGINE.connect(body.get("port"), body.get("baud", 921600))
                self._send_json({"ok": ok, "connected": ok, "message": msg})
            return

        if path == "/api/tare":
            ENGINE.tare()
            self._send_json({"ok": True})
            return

        if path == "/api/reset_metrics":
            ENGINE.reset_metrics()
            self._send_json({"ok": True})
            return

        if path == "/api/axis":
            ok = ENGINE.set_axis(body.get("axis", "z"))
            self._send_json({"ok": ok, "axis": ENGINE.flex_axis})
            return

        if path == "/api/sim":
            ENGINE.set_sim(body.get("enabled", False), body.get("speed", 1.0))
            self._send_json({"ok": True, "sim_mode": ENGINE.sim_mode})
            return

        if path == "/api/record":
            if ENGINE.recording:
                _, fname, rows = ENGINE.stop_recording()
                self._send_json({"ok": True, "active": False, "filename": fname, "rows": rows})
            else:
                _, fname = ENGINE.start_recording()
                self._send_json({"ok": True, "active": True, "filename": fname})
            return

        self.send_error(HTTPStatus.NOT_FOUND, "Unknown endpoint")


def open_native_app_window(url):
    edge_paths = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    for ep in edge_paths:
        if os.path.exists(ep):
            try:
                subprocess.Popen([ep, f"--app={url}", "--window-size=1440,900"])
                return
            except Exception:
                pass
    webbrowser.open(url)


def main():
    global ENGINE
    parser = argparse.ArgumentParser(description="KNTX Athlete Studio — Liquid Glass Biomechanics App")
    parser.add_argument("--port", default="COM4", help="Puerto COM del Gateway ESP32-S3 o 'BLE'")
    parser.add_argument("--ble", action="store_true", help="Conectar sin cables por Bluetooth LE (KNTX_Gateway_S3)")
    parser.add_argument("--baud", type=int, default=921600)
    parser.add_argument("--http-port", type=int, default=8765)
    parser.add_argument("--auto-connect", action="store_true", default=True)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    target_port = "BLE" if args.ble else args.port
    ENGINE = KntxEngine(default_port=target_port, baud=args.baud)

    if args.ble:
        ENGINE.connect("BLE", args.baud)
    elif args.auto_connect:
        ports = [p.device for p in serial.tools.list_ports.comports()]
        if args.port in ports:
            ENGINE.connect(args.port, args.baud)
        elif HAS_BLEAK:
            ENGINE.connect("BLE", args.baud)

    server = ThreadingHTTPServer(("0.0.0.0", args.http_port), KntxHttpHandler)
    local_url = f"http://127.0.0.1:{args.http_port}"
    lan_ip = "127.0.0.1"
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s_ip:
            s_ip.connect(("8.8.8.8", 80))
            lan_ip = s_ip.getsockname()[0]
    except Exception:
        try:
            lan_ip = socket.gethostbyname(socket.gethostname())
        except Exception:
            lan_ip = "127.0.0.1"
    print(f"\n  [KNTX ATHLETE STUDIO] Servidor activo en {local_url}")
    print(f"  [iPad / iPhone Wi-Fi] Abre Safari en: http://{lan_ip}:{args.http_port}")
    print("  Presiona Ctrl+C en esta ventana para cerrar la aplicación.\n")

    if not args.no_browser:
        threading.Timer(0.4, open_native_app_window, args=[local_url]).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nCerrando KNTX Athlete Studio...")
    finally:
        ENGINE.disconnect()
        server.server_close()


if __name__ == "__main__":
    main()
