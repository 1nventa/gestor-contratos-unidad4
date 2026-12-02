"""URL, token y usuario, guardados en un archivo local. Equivale a las preferencias del corte 3."""

from __future__ import annotations

import json
from pathlib import Path


class Sesion:
    def __init__(self, ruta: Path, url_inicial: str) -> None:
        self.ruta = ruta
        self.url = url_inicial
        self.token = ""
        self.username = ""
        self.cargar()

    def cargar(self) -> None:
        if not self.ruta.is_file():
            return
        try:
            datos = json.loads(self.ruta.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        self.url = (datos.get("url") or self.url).rstrip("/")
        self.token = datos.get("token") or ""
        self.username = datos.get("username") or ""

    def guardar(self) -> None:
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        self.ruta.write_text(
            json.dumps(
                {"url": self.url, "token": self.token, "username": self.username},
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    def fijar_url(self, url: str) -> str:
        limpia = (url or "").strip()
        while limpia.endswith("/"):
            limpia = limpia[:-1]
        if not limpia.startswith(("http://", "https://")):
            raise ValueError("La URL debe empezar por http:// o https://")
        self.url = limpia
        self.guardar()
        return limpia

    def entrar(self, token: str, username: str) -> None:
        self.token = token
        self.username = username
        self.guardar()

    def salir(self) -> None:
        self.token = ""
        self.username = ""
        self.guardar()
