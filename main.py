"""Gestor de Contratos, corte 4. Ejercicio 16 en Kivy."""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("KIVY_NO_ARGS", "1")

from kivy.config import Config

Config.set("graphics", "width", "420")
Config.set("graphics", "height", "820")
Config.set("graphics", "resizable", "1")
Config.set("input", "mouse", "mouse,multitouch_on_demand")
Config.set("kivy", "keyboard_mode", "system")

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.factory import Factory
from kivy.lang import Builder

from cliente.api import Api
from cliente.pantallas import (
    PantallaContratos,
    PantallaLogin,
    PantallaMenu,
    PantallaRegistro,
    PantallaUsuarios,
)
from cliente.sensores import Gps, RelojDispositivo
from cliente.sesion import Sesion

RAIZ = Path(__file__).resolve().parent


class GestorApp(App):
    def build(self):
        self.title = "Gestor de Contratos"
        self.sesion = Sesion(RAIZ / "datos" / "sesion.json", "http://127.0.0.1:8000")
        self.api = Api(self.sesion)
        self.reloj = RelojDispositivo()
        self.gps = Gps()
        self.ocupado = False
        Builder.load_file(str(RAIZ / "cliente" / "interfaz.kv"))
        Window.clearcolor = (0.969, 0.980, 0.988, 1)
        Window.softinput_mode = "resize"
        raiz = Factory.Raiz()
        pantallas = raiz.ids.pantallas
        pantallas.add_widget(PantallaLogin(name="login"))
        pantallas.add_widget(PantallaRegistro(name="registro"))
        pantallas.add_widget(PantallaMenu(name="menu"))
        pantallas.add_widget(PantallaContratos(name="contratos"))
        pantallas.add_widget(PantallaUsuarios(name="usuarios"))
        return raiz

    def on_start(self):
        if self.sesion.token:
            self.root.ids["pantallas"].current = "menu"
        if os.environ.get("PROBAR_UI") == "1":
            Clock.schedule_once(lambda _dt: self.stop(), 1.2)

    def avisar(self, texto: str, ok: bool = True) -> None:
        barra = self.root.ids.aviso
        barra.fondo = (0.145, 0.455, 0.275, 1) if ok else (0.780, 0.180, 0.180, 1)
        barra.text = texto
        barra.opacity = 1
        barra.height = 48
        Clock.unschedule(self._ocultar_aviso)
        Clock.schedule_once(self._ocultar_aviso, 4)

    def _ocultar_aviso(self, _dt) -> None:
        barra = self.root.ids.aviso
        barra.height = 0
        barra.opacity = 0
        barra.text = ""


if __name__ == "__main__":
    GestorApp().run()
