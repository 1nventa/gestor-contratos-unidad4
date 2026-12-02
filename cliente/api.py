"""Llamadas HTTP al API REST del corte 2."""

from __future__ import annotations

import json
from urllib import error, parse, request

from cliente.sesion import Sesion


class ErrorApi(Exception):
    pass


def parametro(valor: str) -> str:
    return parse.quote(valor or "", safe="")


class Api:
    def __init__(self, sesion: Sesion) -> None:
        self.sesion = sesion

    def pedir(self, metodo: str, ruta: str, cuerpo: dict | None = None, con_token: bool = True) -> dict:
        url = self.sesion.url + ruta
        datos = None
        cabeceras = {"Accept": "application/json"}
        if con_token and self.sesion.token:
            cabeceras["Authorization"] = "Bearer " + self.sesion.token
        if cuerpo is not None:
            datos = json.dumps(cuerpo, ensure_ascii=False).encode("utf-8")
            cabeceras["Content-Type"] = "application/json; charset=UTF-8"
        peticion = request.Request(url, data=datos, headers=cabeceras, method=metodo)
        try:
            with request.urlopen(peticion, timeout=20) as respuesta:
                texto = respuesta.read().decode("utf-8")
        except error.HTTPError as fallo:
            texto = fallo.read().decode("utf-8", errors="replace")
        except error.URLError as fallo:
            raise ErrorApi("El API no respondió. Revise la URL.") from fallo
        if not texto.strip():
            raise ErrorApi("El API no respondió. Revise la URL.")
        try:
            carga = json.loads(texto)
        except json.JSONDecodeError as fallo:
            raise ErrorApi("El API respondió algo que no es JSON. Revise la URL.") from fallo
        if not isinstance(carga, dict) or not carga.get("ok"):
            mensaje = carga.get("mensaje") if isinstance(carga, dict) else ""
            raise ErrorApi(mensaje or "Error del API")
        return carga
