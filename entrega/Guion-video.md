# Guion del video — corte 4

Graba mirando a la cámara al empezar y al cerrar. El resto puede ser la pantalla, con tu voz. Unos 8 minutos alcanzan.

## Antes de grabar

1. Deja el API encendido:

```powershell
cd "C:\Users\1nventaowo1\Documents\Desarrollo de apps\UNIDAD1\unidad2\backend"
.\.venv\Scripts\python.exe -m uvicorn gestor.adaptadores.api.main:app --host 0.0.0.0 --port 8000
```

2. Abre la app:

```powershell
cd "C:\Users\1nventaowo1\Documents\Desarrollo de apps\UNIDAD1\unidad4"
.\.venv\Scripts\python.exe main.py
```

3. Ten a la vista el código en `cliente` (api.py, sensores.py, pantallas.py) y, si el correo no está configurado, la carpeta `unidad2\backend\datos\buzon`.

## Qué decir

1. Presentate: código 7502410053, Carlos Raul Hernandez Lopez, ejercicio 16, Contratos, corte 4.
2. Explica el hilo: el corte 1 fue Kodular con datos en el celular, el 2 el API hexagonal, el 3 Android Studio. Este corte cambia el cliente a Kivy, que está en la lista de frameworks libres. Las tablas y el API siguen iguales.
3. Muestra `cliente/api.py`: las rutas de login, usuarios, contratos y los cuatro reportes. El token va en `Authorization: Bearer`.
4. Muestra `cliente/sensores.py`: el reloj del dispositivo decide vigente o vencido, y el GPS lee la ubicación.
5. En la app: crea un usuario, entra, prueba una clave mala y pide la clave temporal. Si el correo cae en `buzon`, abre el archivo y enseña la línea `CLAVE:`.
6. Entra con esa clave, cámbiala en el menú y abre Contratos.
7. Guarda un contrato con fecha de fin futura (vigente) y otro con fecha de fin pasada (vencido). Señala el reloj, que se mueve cada segundo, y la línea del GPS.
8. Filtra por empresa y por empleado. Esos son los dos reportes de contratos.
9. En Usuarios, crea otro, edítalo, filtra por nombre y por email, e intenta borrar el usuario con el que entraste: el API no deja.
10. Cierra con la cara: el README dice cómo instalarla, el repositorio es público y se subió con git, y el video queda en YouTube o Vimeo.
