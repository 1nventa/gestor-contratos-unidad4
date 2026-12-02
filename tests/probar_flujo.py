"""Prueba el reloj, la sesión y el flujo contra el API del corte 2."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from cliente.api import Api, ErrorApi
from cliente.sensores import RelojDispositivo, interpretar_gps
from cliente.sesion import Sesion


def probar_reloj() -> None:
    reloj = RelojDispositivo()
    assert reloj.estado("") == "--"
    assert reloj.estado("no-es-fecha") == "--"
    assert reloj.estado("01/01/2020") == "vencido"
    assert reloj.estado("01/01/2099") == "vigente"
    assert ":" in reloj.texto()
    print("reloj ok")


def probar_gps() -> None:
    assert interpretar_gps("DENIED") == "GPS: conceda el permiso de ubicación"
    assert interpretar_gps("DISABLED") == "GPS: active la ubicación del dispositivo"
    assert interpretar_gps("WAIT") == "GPS: buscando ubicación"
    assert interpretar_gps("10.3910,-75.4794") == "GPS: 10.39100, -75.47940"
    assert interpretar_gps("999,999") == "GPS: no disponible"
    print("gps ok")


def probar_sesion() -> None:
    carpeta = Path(tempfile.mkdtemp())
    ruta = carpeta / "sesion.json"
    sesion = Sesion(ruta, "http://127.0.0.1:8000")
    sesion.fijar_url("http://127.0.0.1:8000/")
    assert sesion.url == "http://127.0.0.1:8000"
    try:
        sesion.fijar_url("192.168.1.20:8000")
        raise AssertionError("debio rechazar la URL")
    except ValueError:
        pass
    sesion.entrar("token-1", "carlos")
    otra = Sesion(ruta, "http://127.0.0.1:8000")
    assert otra.token == "token-1"
    assert otra.username == "carlos"
    otra.salir()
    assert Sesion(ruta, "http://127.0.0.1:8000").token == ""
    print("sesion ok")


def probar_api() -> None:
    base = os.environ.get("API_URL", "http://127.0.0.1:8000")
    sesion = Sesion(Path(tempfile.mkdtemp()) / "sesion.json", base)
    sesion.fijar_url(base)
    api = Api(sesion)
    marca = "u4prueba"
    usuario = marca
    email = f"{marca}@example.com"
    try:
        api.pedir(
            "POST",
            "/api/usuarios",
            {
                "username": usuario,
                "password": "clave123",
                "nombre": "Prueba Unidad 4",
                "email": email,
            },
            con_token=False,
        )
    except ErrorApi as error:
        if "ya existe" not in str(error) and "ya esta registrado" not in str(error):
            raise
    entrada = api.pedir(
        "POST",
        "/api/sesion",
        {"username": usuario, "password": "clave123"},
        con_token=False,
    )
    assert entrada["token"]
    sesion.entrar(entrada["token"], entrada["username"])
    try:
        api.pedir("POST", "/api/sesion", {"username": usuario, "password": "mala"}, con_token=False)
        raise AssertionError("la clave mala no debio entrar")
    except ErrorApi:
        pass
    aviso = api.pedir("POST", "/api/sesion/recuperar", {"email": email}, con_token=False)
    assert "clave" in aviso["mensaje"].lower()
    # La recuperacion reemplaza la clave. Se lee del buzon local del corte 2.
    buzon = Path(r"C:\Users\1nventaowo1\Documents\Desarrollo de apps\UNIDAD1\unidad2\backend\datos\buzon")
    temporal = ""
    if buzon.is_dir():
        archivos = sorted(buzon.glob("*.txt"), key=lambda ruta: ruta.stat().st_mtime, reverse=True)
        for archivo in archivos[:5]:
            texto = archivo.read_text(encoding="utf-8", errors="replace")
            if email in texto and "CLAVE:" in texto:
                temporal = texto.split("CLAVE:", 1)[1].strip().splitlines()[0].strip()
                break
    if not temporal:
        raise SystemExit("No encontre la clave temporal en el buzon. Revise el correo del API.")
    entrada = api.pedir(
        "POST",
        "/api/sesion",
        {"username": usuario, "password": temporal},
        con_token=False,
    )
    sesion.entrar(entrada["token"], entrada["username"])
    api.pedir("PUT", "/api/sesion/clave", {"actual": temporal, "nueva": "clave123"})
    otro = marca + "b"
    otro_email = f"{otro}@example.com"
    try:
        api.pedir(
            "POST",
            "/api/usuarios",
            {"username": otro, "password": "clave123", "nombre": "Otro Unidad 4", "email": otro_email},
        )
    except ErrorApi as error:
        if "ya existe" not in str(error) and "ya esta registrado" not in str(error):
            raise
    por_nombre = api.pedir("GET", "/api/reportes/usuarios-por-nombre?nombre=" + "Unidad%204")
    assert any(u["username"] == usuario for u in por_nombre["usuarios"])
    por_email = api.pedir("GET", "/api/reportes/usuarios-por-email?email=" + email)
    assert any(u["username"] == usuario for u in por_email["usuarios"])
    creado = api.pedir(
        "POST",
        "/api/contratos",
        {
            "fechaFirma": "01/12/2026",
            "fechaInicio": "02/12/2026",
            "fechaFin": "31/12/2026",
            "empresa": "Empresa U4",
            "empleado": "Empleado U4",
            "funciones": "Probar el corte 4",
            "monto": "1800000",
            "frecuenciaDePago": "Mensual",
        },
    )
    contrato_id = creado["contrato"]["id"]
    assert RelojDispositivo().estado(creado["contrato"]["fechaFin"]) == "vigente"
    vencido = api.pedir(
        "POST",
        "/api/contratos",
        {
            "fechaFirma": "01/01/2020",
            "fechaInicio": "02/01/2020",
            "fechaFin": "03/01/2020",
            "empresa": "Empresa U4",
            "empleado": "Empleado U4",
            "funciones": "Contrato viejo",
            "monto": "10",
            "frecuenciaDePago": "Anual",
        },
    )
    assert RelojDispositivo().estado(vencido["contrato"]["fechaFin"]) == "vencido"
    por_empresa = api.pedir("GET", "/api/reportes/contratos-por-empresa?empresa=Empresa%20U4")
    assert any(c["id"] == contrato_id for c in por_empresa["contratos"])
    por_empleado = api.pedir("GET", "/api/reportes/contratos-por-empleado?empleado=Empleado%20U4")
    assert any(c["id"] == contrato_id for c in por_empleado["contratos"])
    api.pedir("DELETE", f"/api/contratos/{contrato_id}")
    api.pedir("DELETE", f"/api/contratos/{vencido['contrato']['id']}")
    api.pedir("DELETE", f"/api/usuarios/{otro}")
    print("api ok", usuario)


if __name__ == "__main__":
    probar_reloj()
    probar_gps()
    probar_sesion()
    if os.environ.get("PROBAR_API") == "1":
        probar_api()
    print("listo")
