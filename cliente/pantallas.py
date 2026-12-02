"""Pantallas del Gestor de Contratos. Mismas funciones que el corte 3, en Kivy."""

from __future__ import annotations

import threading
from datetime import date

from kivy.app import App
from kivy.clock import Clock
from kivy.properties import ListProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import Screen
from kivy.uix.spinner import Spinner

from cliente.api import parametro
from cliente.sensores import RelojDispositivo

FRECUENCIAS = (
    "Semanal",
    "Quincenal",
    "Mensual",
    "Bimestral",
    "Trimestral",
    "Semestral",
    "Anual",
)


def aplicacion():
    return App.get_running_app()


def en_fondo(trabajo, luego) -> None:
    app = aplicacion()
    if app.ocupado:
        return
    app.ocupado = True

    def correr():
        try:
            valor = trabajo()
        except Exception as error:
            mensaje = str(error) or "Error de red"

            def fallar(_dt):
                app.ocupado = False
                app.avisar(mensaje, ok=False)

            Clock.schedule_once(fallar)
            return

        def seguir(_dt):
            app.ocupado = False
            luego(valor)

        Clock.schedule_once(seguir)

    threading.Thread(target=correr, daemon=True).start()


class BarraAviso(Label):
    fondo = ListProperty([0.220, 0.631, 0.408, 1])


class PopupFecha(Popup):
    def __init__(self, destino, al_elegir, **kwargs):
        super().__init__(title="Elegir fecha", size_hint=(0.92, 0.52), auto_dismiss=True, **kwargs)
        hoy = date.today()
        self.destino = destino
        self.al_elegir = al_elegir
        self.dia = Spinner(values=[f"{d:02d}" for d in range(1, 32)], text=f"{hoy.day:02d}")
        self.mes = Spinner(values=[f"{m:02d}" for m in range(1, 13)], text=f"{hoy.month:02d}")
        self.anio = Spinner(
            values=[str(a) for a in range(hoy.year - 8, hoy.year + 9)],
            text=str(hoy.year),
        )
        for spinner in (self.dia, self.mes, self.anio):
            spinner.size_hint_y = None
            spinner.height = 44
        aceptar = Button(text="Aceptar", size_hint_y=None, height=46)
        cancelar = Button(text="Cancelar", size_hint_y=None, height=46)
        aceptar.bind(on_release=self._aceptar)
        cancelar.bind(on_release=lambda *_: self.dismiss())
        caja = BoxLayout(orientation="vertical", spacing=8, padding=12)
        caja.add_widget(Label(text="Día, mes y año", size_hint_y=None, height=28))
        fila = BoxLayout(size_hint_y=None, height=44, spacing=8)
        fila.add_widget(self.dia)
        fila.add_widget(self.mes)
        fila.add_widget(self.anio)
        caja.add_widget(fila)
        acciones = BoxLayout(size_hint_y=None, height=46, spacing=8)
        acciones.add_widget(cancelar)
        acciones.add_widget(aceptar)
        caja.add_widget(acciones)
        self.content = caja

    def _aceptar(self, *_args):
        try:
            fecha = date(int(self.anio.text), int(self.mes.text), int(self.dia.text))
        except ValueError:
            aplicacion().avisar("Esa fecha no existe.", ok=False)
            return
        self.destino.text = fecha.strftime("%d/%m/%Y")
        self.dismiss()
        if self.al_elegir:
            self.al_elegir()


def _boton_fila(texto, elegido, al_tocar):
    boton = Button(
        text=texto,
        size_hint_y=None,
        height=46,
        background_normal="",
        background_down="",
        background_color=(0.73, 0.84, 0.95, 1) if elegido else (0.93, 0.95, 0.97, 1),
        color=(0.10, 0.14, 0.20, 1),
        font_size="14sp",
        halign="left",
        valign="middle",
        padding=(12, 0),
    )
    boton.bind(size=lambda widget, *_: setattr(widget, "text_size", (widget.width - 20, widget.height)))
    boton.bind(on_release=lambda *_: al_tocar())
    return boton


def pintar_filas(caja, textos, indice_elegido, al_tocar) -> None:
    caja.clear_widgets()
    if not textos:
        caja.add_widget(
            Label(
                text="Sin registros",
                color=(0.45, 0.49, 0.55, 1),
                size_hint_y=None,
                height=46,
            )
        )
        caja.height = 46
        return
    for indice, texto in enumerate(textos):
        caja.add_widget(_boton_fila(texto, indice == indice_elegido, lambda i=indice: al_tocar(i)))
    caja.height = 46 * len(textos) + 6 * (len(textos) - 1)


class PantallaLogin(Screen):
    def on_pre_enter(self):
        if not self.ids.url.text:
            self.ids.url.text = aplicacion().sesion.url
        self.ids.clave.text = ""

    def entrar(self):
        try:
            aplicacion().sesion.fijar_url(self.ids.url.text)
        except ValueError as error:
            aplicacion().avisar(str(error), ok=False)
            return
        usuario = self.ids.usuario.text.strip()
        clave = self.ids.clave.text
        if not usuario or not clave:
            aplicacion().avisar("Escriba la URL del API, el usuario y la clave.", ok=False)
            return

        def trabajo():
            return aplicacion().api.pedir(
                "POST",
                "/api/sesion",
                {"username": usuario, "password": clave},
                con_token=False,
            )

        def luego(respuesta):
            aplicacion().sesion.entrar(respuesta["token"], respuesta["username"])
            self.manager.current = "menu"

        en_fondo(trabajo, luego)

    def recuperar(self):
        try:
            aplicacion().sesion.fijar_url(self.ids.url.text)
        except ValueError as error:
            aplicacion().avisar(str(error), ok=False)
            return
        email = self.ids.email.text.strip()
        if not email:
            aplicacion().avisar("Escriba la URL del API y el email.", ok=False)
            return

        def trabajo():
            return aplicacion().api.pedir(
                "POST",
                "/api/sesion/recuperar",
                {"email": email},
                con_token=False,
            )

        en_fondo(trabajo, lambda respuesta: aplicacion().avisar(respuesta.get("mensaje", "Listo")))

    def ir_registro(self):
        try:
            aplicacion().sesion.fijar_url(self.ids.url.text)
        except ValueError as error:
            aplicacion().avisar(str(error), ok=False)
            return
        self.manager.current = "registro"


class PantallaRegistro(Screen):
    def registrar(self):
        nombre = self.ids.nombre.text.strip()
        usuario = self.ids.usuario.text.strip()
        email = self.ids.email.text.strip()
        clave = self.ids.clave.text
        clave2 = self.ids.clave2.text
        if not aplicacion().sesion.url or not nombre or not usuario or not email or not clave:
            aplicacion().avisar("Complete todos los datos. La URL se guarda en el inicio.", ok=False)
            return
        if "@" not in email:
            aplicacion().avisar("El email no es válido.", ok=False)
            return
        if clave != clave2:
            aplicacion().avisar("Las claves no coinciden.", ok=False)
            return

        def trabajo():
            return aplicacion().api.pedir(
                "POST",
                "/api/usuarios",
                {"username": usuario, "password": clave, "nombre": nombre, "email": email},
                con_token=False,
            )

        def luego(_respuesta):
            self.ids.nombre.text = ""
            self.ids.usuario.text = ""
            self.ids.email.text = ""
            self.ids.clave.text = ""
            self.ids.clave2.text = ""
            aplicacion().avisar("Usuario creado. Ya puede iniciar sesión.")
            self.manager.current = "login"

        en_fondo(trabajo, luego)


class PantallaMenu(Screen):
    def on_pre_enter(self):
        if not aplicacion().sesion.token:
            self.manager.current = "login"
            return
        self.ids.sesion.text = "Usuario: " + aplicacion().sesion.username

    def cambiar_clave(self):
        actual = self.ids.actual.text
        nueva = self.ids.nueva.text
        if not actual or not nueva:
            aplicacion().avisar("Escriba la clave actual y la nueva.", ok=False)
            return

        def trabajo():
            return aplicacion().api.pedir(
                "PUT",
                "/api/sesion/clave",
                {"actual": actual, "nueva": nueva},
            )

        def luego(respuesta):
            self.ids.actual.text = ""
            self.ids.nueva.text = ""
            aplicacion().avisar(respuesta.get("mensaje", "Clave actualizada"))

        en_fondo(trabajo, luego)

    def salir(self):
        aplicacion().sesion.salir()
        self.manager.current = "login"


class PantallaContratos(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._tick = None
        self.contratos = []
        self.id_seleccionado = 0
        self.indice = -1

    def on_pre_enter(self):
        if not aplicacion().sesion.token:
            self.manager.current = "login"
            return
        if self._tick is None:
            self._tick = Clock.schedule_interval(self._tick_reloj, 1)
        self._tick_reloj(0)
        aplicacion().gps.iniciar(self._mostrar_gps)
        self.cargar("/api/contratos")

    def on_leave(self):
        if self._tick is not None:
            self._tick.cancel()
            self._tick = None
        aplicacion().gps.detener()

    def _tick_reloj(self, _dt):
        self.ids.reloj.text = "Reloj: " + aplicacion().reloj.texto()
        self.pintar_estado()

    def _mostrar_gps(self, texto):
        if self.manager is not None:
            self.ids.gps.text = texto

    def pintar_estado(self):
        if "estado" not in self.ids:
            return
        estado = aplicacion().reloj.estado(self.ids.fecha_fin.text)
        self.ids.estado.text = "Estado: " + estado
        if estado == "vigente":
            self.ids.estado.color = (0.145, 0.455, 0.275, 1)
        elif estado == "vencido":
            self.ids.estado.color = (0.780, 0.180, 0.180, 1)
        else:
            self.ids.estado.color = (0.290, 0.333, 0.408, 1)

    def cargar(self, ruta):
        def trabajo():
            return aplicacion().api.pedir("GET", ruta)

        def luego(respuesta):
            self.contratos = respuesta.get("contratos") or []
            self._pintar()

        en_fondo(trabajo, luego)

    def _pintar(self):
        textos = [
            f"{c.get('id')} | {c.get('empresa')} | {c.get('empleado')} | {c.get('monto')}"
            for c in self.contratos
        ]
        pintar_filas(self.ids.lista, textos, self.indice, self.mostrar)

    def mostrar(self, indice):
        contrato = self.contratos[indice]
        self.indice = indice
        self.id_seleccionado = int(contrato.get("id") or 0)
        self.ids.fecha_firma.text = contrato.get("fechaFirma") or ""
        self.ids.fecha_inicio.text = contrato.get("fechaInicio") or ""
        self.ids.fecha_fin.text = contrato.get("fechaFin") or ""
        self.ids.empresa.text = contrato.get("empresa") or ""
        self.ids.empleado.text = contrato.get("empleado") or ""
        self.ids.funciones.text = contrato.get("funciones") or ""
        self.ids.monto.text = str(contrato.get("monto") or "")
        frecuencia = contrato.get("frecuenciaDePago") or "Seleccionar frecuencia"
        self.ids.frecuencia.text = frecuencia
        self.pintar_estado()
        self._pintar()

    def filtrar(self):
        empresa = self.ids.buscar_empresa.text.strip()
        empleado = self.ids.buscar_empleado.text.strip()
        if not empresa and not empleado:
            aplicacion().avisar("Escriba la empresa, el empleado o los dos.", ok=False)
            return
        if empresa and not empleado:
            ruta = "/api/reportes/contratos-por-empresa?empresa=" + parametro(empresa)
        elif empleado and not empresa:
            ruta = "/api/reportes/contratos-por-empleado?empleado=" + parametro(empleado)
        else:
            ruta = "/api/contratos?empresa=" + parametro(empresa) + "&empleado=" + parametro(empleado)
        self.cargar(ruta)

    def ver_todos(self):
        self.ids.buscar_empresa.text = ""
        self.ids.buscar_empleado.text = ""
        self.cargar("/api/contratos")

    def abrir_fecha(self, campo):
        PopupFecha(campo, self.pintar_estado).open()

    def guardar(self):
        firma = self.ids.fecha_firma.text.strip()
        inicio = self.ids.fecha_inicio.text.strip()
        fin = self.ids.fecha_fin.text.strip()
        empresa = self.ids.empresa.text.strip()
        empleado = self.ids.empleado.text.strip()
        funciones = self.ids.funciones.text.strip()
        monto = self.ids.monto.text.strip()
        frecuencia = self.ids.frecuencia.text
        if (
            not empresa
            or not empleado
            or not funciones
            or not monto
            or frecuencia not in FRECUENCIAS
            or not firma
            or not inicio
            or not fin
        ):
            aplicacion().avisar(
                "Complete fechas, empresa, empleado, funciones, monto y frecuencia.",
                ok=False,
            )
            return
        reloj = RelojDispositivo()
        if reloj.estado(firma) == "--" or reloj.estado(inicio) == "--" or reloj.estado(fin) == "--":
            aplicacion().avisar("Use fechas con formato dd/MM/yyyy.", ok=False)
            return
        try:
            fecha_firma = date.fromisoformat(_iso(firma))
            fecha_inicio = date.fromisoformat(_iso(inicio))
            fecha_fin = date.fromisoformat(_iso(fin))
        except ValueError:
            aplicacion().avisar("Use fechas con formato dd/MM/yyyy.", ok=False)
            return
        if fecha_inicio < fecha_firma:
            aplicacion().avisar("La fecha de inicio no puede ser anterior a la fecha de firma.", ok=False)
            return
        if fecha_fin < fecha_inicio:
            aplicacion().avisar("La fecha de fin no puede ser anterior a la fecha de inicio.", ok=False)
            return
        try:
            if float(monto.replace(" ", "").replace(",", ".")) <= 0:
                raise ValueError
        except ValueError:
            aplicacion().avisar("El monto debe ser un numero mayor que 0", ok=False)
            return
        cuerpo = {
            "fechaFirma": firma,
            "fechaInicio": inicio,
            "fechaFin": fin,
            "empresa": empresa,
            "empleado": empleado,
            "funciones": funciones,
            "monto": monto,
            "frecuenciaDePago": frecuencia,
        }
        if self.id_seleccionado:
            metodo, ruta = "PUT", f"/api/contratos/{self.id_seleccionado}"
        else:
            metodo, ruta = "POST", "/api/contratos"

        def trabajo():
            return aplicacion().api.pedir(metodo, ruta, cuerpo)

        def luego(respuesta):
            aplicacion().avisar(respuesta.get("mensaje", "Contrato guardado"))
            self.limpiar()
            self.cargar("/api/contratos")

        en_fondo(trabajo, luego)

    def eliminar(self):
        if not self.id_seleccionado:
            aplicacion().avisar("Seleccione un contrato de la lista.", ok=False)
            return
        ruta = f"/api/contratos/{self.id_seleccionado}"

        def trabajo():
            return aplicacion().api.pedir("DELETE", ruta)

        def luego(_respuesta):
            aplicacion().avisar("Contrato eliminado")
            self.limpiar()
            self.cargar("/api/contratos")

        en_fondo(trabajo, luego)

    def limpiar(self):
        self.id_seleccionado = 0
        self.indice = -1
        self.ids.fecha_firma.text = ""
        self.ids.fecha_inicio.text = ""
        self.ids.fecha_fin.text = ""
        self.ids.empresa.text = ""
        self.ids.empleado.text = ""
        self.ids.funciones.text = ""
        self.ids.monto.text = ""
        self.ids.frecuencia.text = "Seleccionar frecuencia"
        self.pintar_estado()
        self._pintar()


class PantallaUsuarios(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.usuarios = []
        self.seleccionado = ""
        self.indice = -1

    def on_pre_enter(self):
        if not aplicacion().sesion.token:
            self.manager.current = "login"
            return
        self.cargar("/api/usuarios")

    def cargar(self, ruta):
        def trabajo():
            return aplicacion().api.pedir("GET", ruta)

        def luego(respuesta):
            self.usuarios = respuesta.get("usuarios") or []
            self._pintar()

        en_fondo(trabajo, luego)

    def _pintar(self):
        textos = [
            f"{u.get('username')} | {u.get('nombre')} | {u.get('email')}"
            for u in self.usuarios
        ]
        pintar_filas(self.ids.lista, textos, self.indice, self.mostrar)

    def mostrar(self, indice):
        usuario = self.usuarios[indice]
        self.indice = indice
        self.seleccionado = usuario.get("username") or ""
        self.ids.usuario.text = self.seleccionado
        self.ids.usuario.disabled = True
        self.ids.nombre.text = usuario.get("nombre") or ""
        self.ids.email.text = usuario.get("email") or ""
        self.ids.clave.text = ""
        self._pintar()

    def filtrar(self):
        nombre = self.ids.buscar_nombre.text.strip()
        email = self.ids.buscar_email.text.strip()
        if not nombre and not email:
            aplicacion().avisar("Escriba el nombre, el email o los dos.", ok=False)
            return
        if nombre and not email:
            ruta = "/api/reportes/usuarios-por-nombre?nombre=" + parametro(nombre)
        elif email and not nombre:
            ruta = "/api/reportes/usuarios-por-email?email=" + parametro(email)
        else:
            ruta = "/api/usuarios?nombre=" + parametro(nombre) + "&email=" + parametro(email)
        self.cargar(ruta)

    def ver_todos(self):
        self.ids.buscar_nombre.text = ""
        self.ids.buscar_email.text = ""
        self.cargar("/api/usuarios")

    def guardar(self):
        nombre = self.ids.nombre.text.strip()
        usuario = self.ids.usuario.text.strip()
        email = self.ids.email.text.strip()
        clave = self.ids.clave.text
        if not nombre or not usuario or not email:
            aplicacion().avisar("Complete nombre, usuario y email.", ok=False)
            return
        if "@" not in email:
            aplicacion().avisar("El email no es válido.", ok=False)
            return
        if not self.seleccionado and not clave.strip():
            aplicacion().avisar("Escriba una clave para el usuario nuevo.", ok=False)
            return
        cuerpo = {"username": usuario, "password": clave, "nombre": nombre, "email": email}
        if self.seleccionado:
            metodo, ruta = "PUT", "/api/usuarios/" + parametro(self.seleccionado)
        else:
            metodo, ruta = "POST", "/api/usuarios"

        def trabajo():
            return aplicacion().api.pedir(metodo, ruta, cuerpo)

        def luego(respuesta):
            aplicacion().avisar(respuesta.get("mensaje", "Usuario guardado"))
            self.limpiar()
            self.cargar("/api/usuarios")

        en_fondo(trabajo, luego)

    def eliminar(self):
        if not self.seleccionado:
            aplicacion().avisar("Seleccione un usuario de la lista.", ok=False)
            return
        ruta = "/api/usuarios/" + parametro(self.seleccionado)

        def trabajo():
            return aplicacion().api.pedir("DELETE", ruta)

        def luego(respuesta):
            aplicacion().avisar(respuesta.get("mensaje", "Usuario eliminado"))
            self.limpiar()
            self.cargar("/api/usuarios")

        en_fondo(trabajo, luego)

    def limpiar(self):
        self.seleccionado = ""
        self.indice = -1
        self.ids.usuario.text = ""
        self.ids.usuario.disabled = False
        self.ids.nombre.text = ""
        self.ids.email.text = ""
        self.ids.clave.text = ""
        self._pintar()


def _iso(fecha: str) -> str:
    dia, mes, anio = fecha.split("/")
    return f"{int(anio):04d}-{int(mes):02d}-{int(dia):02d}"
