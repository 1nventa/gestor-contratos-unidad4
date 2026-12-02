# Gestor de Contratos — ejercicio 16, corte 4

App en Kivy (Python) para el mismo ejercicio de contratos. Los datos no se guardan en el celular: la app llama al API REST del corte 2, el de arquitectura hexagonal.

- Código - alumno: 7502410053 - Carlos Raul Hernandez Lopez
- Correo: chernandezl1@unicartagena.edu.co
- Repositorio: https://github.com/1nventa/gestor-contratos-unidad4
- API del corte 2: https://github.com/1nventa/gestor-contratos-unidad2
- Tecnología: Kivy, de la lista de frameworks libres del corte 4

## Qué hace

- Crear usuario, iniciar sesión y pedir una clave temporal al correo
- Cambiar la clave y cerrar sesión
- CRUD de usuarios y de contratos
- Reportes: usuarios por nombre y por email; contratos por empresa y por empleado
- Reloj del dispositivo: marca el contrato vigente o vencido y muestra la hora
- Ubicación: en Windows usa el servicio de ubicación del sistema; en Android, el GPS del celular

## Abrirla en el computador

1. Deja encendido el API del corte 2:

```powershell
cd "C:\Users\1nventaowo1\Documents\Desarrollo de apps\UNIDAD1\unidad2\backend"
.\.venv\Scripts\python.exe -m uvicorn gestor.adaptadores.api.main:app --host 0.0.0.0 --port 8000
```

2. En otra ventana, instala y abre esta app:

```powershell
cd "C:\Users\1nventaowo1\Documents\Desarrollo de apps\UNIDAD1\unidad4"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

3. En la primera pantalla la URL es `http://127.0.0.1:8000`, sin barra al final.

## La URL según dónde corra

| Dónde corre la app | URL |
| --- | --- |
| Este computador | `http://127.0.0.1:8000` |
| Celular en la misma red Wi-Fi | `http://` más la IPv4 del computador, por ejemplo `http://192.168.1.20:8000` |
| API publicado en Render | la URL `https` que entregue Render |

En el celular, `127.0.0.1` es el propio teléfono. Si no conecta, permite el puerto 8000 en el firewall de Windows.

## Sensores

- **Reloj.** En Contratos la hora del dispositivo se actualiza cada segundo. Con la fecha de hoy se decide si el contrato está vigente o vencido. Las fechas se escriben `dd/mm/aaaa` o se eligen con el botón Elegir. El código está en `cliente/sensores.py`, clase `RelojDispositivo`.
- **GPS.** En Windows se lee la ubicación del sistema. En Android, Plyer usa el GPS del celular y hay que aceptar el permiso. Si Windows tiene la ubicación apagada, la etiqueta lo dice.

## Pantallas

`PantallaLogin` guarda la URL y el token. `PantallaRegistro` crea el usuario. `PantallaMenu` cambia la clave y cierra la sesión. `PantallaContratos` y `PantallaUsuarios` hacen el CRUD y los dos reportes de cada tabla. `Api` arma las peticiones HTTP y `Sesion` guarda el token en `datos/sesion.json`.

El API sigue siendo el del corte 2. No hay que escribir otro backend.

## APK

Kivy se empaqueta para Android con Buildozer, y Buildozer corre en Linux. En Windows se puede usar WSL:

```bash
sudo apt update
sudo apt install -y git zip unzip openjdk-17-jdk python3-pip autoconf libtool pkg-config zlib1g-dev libncurses5-dev libncursesw5-dev libtinfo5 cmake libffi-dev libssl-dev
pip3 install --user buildozer cython
cd /mnt/c/Users/1nventaowo1/Documents/Desarrollo\ de\ apps/UNIDAD1/unidad4
buildozer android debug
```

El APK queda en `bin/`. El archivo `buildozer.spec` ya trae internet y los permisos de ubicación. Mientras no se genere el APK, la entrega se prueba con `python main.py`.

## Probar sin abrir la ventana

Con el API encendido:

```powershell
$env:PROBAR_API = "1"
.\.venv\Scripts\python.exe tests\probar_flujo.py
```

Eso recorre registro, login, clave incorrecta, correo de recuperación, cambio de clave, CRUD, los cuatro reportes y el reloj (vigente o vencido).
