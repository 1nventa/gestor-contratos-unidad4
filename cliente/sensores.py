"""Sensores del corte 4: reloj del dispositivo y ubicación.

El reloj no viene de internet: es la fecha y la hora del computador o del celular.
Con esa fecha se decide si el contrato está vigente o vencido, igual que en los cortes 1, 2 y 3.
La ubicación sale del servicio de Windows o, en Android, del GPS del celular (Plyer).
"""

from __future__ import annotations

import os
import subprocess
import tempfile
import threading
import time
from datetime import datetime


class RelojDispositivo:
    def ahora(self) -> datetime:
        return datetime.now()

    def texto(self) -> str:
        return self.ahora().strftime("%d/%m/%Y %H:%M:%S")

    def estado(self, fecha_fin: str) -> str:
        texto = (fecha_fin or "").strip()
        if not texto or texto.lower().startswith("seleccionar"):
            return "--"
        try:
            fin = datetime.strptime(texto, "%d/%m/%Y").date()
        except ValueError:
            return "--"
        return "vencido" if fin < self.ahora().date() else "vigente"


def interpretar_gps(linea: str) -> str:
    texto = (linea or "").strip()
    if texto == "DENIED":
        return "GPS: conceda el permiso de ubicación"
    if texto == "DISABLED":
        return "GPS: active la ubicación del dispositivo"
    if texto in {"WAIT", ""}:
        return "GPS: buscando ubicación"
    if texto == "ERROR":
        return "GPS: no disponible"
    partes = texto.replace(";", ",").split(",")
    if len(partes) != 2:
        return "GPS: no disponible"
    try:
        latitud = float(partes[0].strip())
        longitud = float(partes[1].strip())
    except ValueError:
        return "GPS: no disponible"
    if not (-90 <= latitud <= 90 and -180 <= longitud <= 180):
        return "GPS: no disponible"
    return f"GPS: {latitud:.5f}, {longitud:.5f}"


def leer_ubicacion_windows() -> str:
    script = """
Add-Type -AssemblyName System.Device
$w = New-Object System.Device.Location.GeoCoordinateWatcher
$w.Start()
$limite = (Get-Date).AddSeconds(6)
while ((Get-Date) -lt $limite) {
  if ($w.Permission -eq 'Denied') { Write-Output 'DENIED'; exit 0 }
  if ($w.Status -eq 'Disabled') { Write-Output 'DISABLED'; exit 0 }
  if ($w.Status -eq 'Ready' -and -not $w.Position.Location.IsUnknown) {
    $cultura = [System.Globalization.CultureInfo]::InvariantCulture
    $lat = $w.Position.Location.Latitude.ToString($cultura)
    $lon = $w.Position.Location.Longitude.ToString($cultura)
    Write-Output ($lat + ',' + $lon)
    exit 0
  }
  Start-Sleep -Milliseconds 400
}
if ($w.Status -eq 'Disabled') { Write-Output 'DISABLED'; exit 0 }
Write-Output 'WAIT'
"""
    ruta = ""
    try:
        with tempfile.NamedTemporaryFile("w", suffix=".ps1", delete=False, encoding="utf-8") as temporal:
            temporal.write(script)
            ruta = temporal.name
        resultado = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", ruta],
            capture_output=True,
            text=True,
            timeout=12,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.TimeoutExpired):
        return "ERROR"
    finally:
        if ruta:
            try:
                os.remove(ruta)
            except OSError:
                pass
    lineas = [linea.strip() for linea in (resultado.stdout or "").splitlines() if linea.strip()]
    return lineas[-1] if lineas else "WAIT"


class Gps:
    """Una sola lectura en segundo plano. En pantalla solo se publica el texto."""

    def __init__(self) -> None:
        self.texto = "GPS: buscando ubicación"
        self._activo = False
        self._al_cambiar = None
        self._hilo = None
        self._gps_android = None
        self._arranque = False

    def iniciar(self, al_cambiar) -> None:
        self._al_cambiar = al_cambiar
        self._activo = True
        if os.environ.get("KIVY_BUILD") == "android" or _es_android():
            self._iniciar_android()
            return
        if os.name != "nt":
            self._publicar("GPS: no disponible en este sistema")
            return
        if self._hilo is None or not self._hilo.is_alive():
            self._hilo = threading.Thread(target=self._bucle_windows, daemon=True)
            self._hilo.start()

    def detener(self) -> None:
        self._activo = False
        self._al_cambiar = None
        if self._gps_android is not None:
            try:
                self._gps_android.stop()
            except Exception:
                pass
            self._gps_android = None

    def _bucle_windows(self) -> None:
        while True:
            if not self._activo:
                time.sleep(0.3)
                continue
            try:
                linea = leer_ubicacion_windows()
            except Exception:
                linea = "ERROR"
            if self._activo:
                self._publicar(interpretar_gps(linea))
            for _ in range(16):
                if not self._activo:
                    break
                time.sleep(0.5)

    def _iniciar_android(self) -> None:
        if self._arranque:
            return
        self._arranque = True
        try:
            from android.permissions import Permission, request_permissions

            request_permissions([Permission.ACCESS_FINE_LOCATION, Permission.ACCESS_COARSE_LOCATION])
        except Exception:
            pass
        try:
            from plyer import gps
        except Exception:
            self._publicar("GPS: no disponible")
            return

        def al_ubicar(**datos):
            latitud = datos.get("lat")
            longitud = datos.get("lon")
            if latitud is None or longitud is None:
                return
            self._publicar(interpretar_gps(f"{latitud},{longitud}"))

        gps.configure(on_location=al_ubicar)
        gps.start(minTime=5000, minDistance=5)
        self._gps_android = gps

    def _publicar(self, texto: str) -> None:
        self.texto = texto
        callback = self._al_cambiar
        if callback is None:
            return
        try:
            from kivy.clock import Clock

            Clock.schedule_once(lambda dt: callback(texto))
        except Exception:
            callback(texto)


def _es_android() -> bool:
    try:
        from kivy.utils import platform

        return platform == "android"
    except Exception:
        return False
