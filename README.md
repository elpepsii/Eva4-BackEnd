# Fundación Mononos · API REST de mascotas

Evaluación 4 · Backend con Framework Django · Unidad 3 (API RESTful con integración a base de datos).

Este proyecto parte de la aplicación web de la evaluación anterior y le agrega una **API REST** (Django REST Framework) para administrar la tabla **Mascota**, incluida su **imagen**. La aplicación web original sigue funcionando igual.

- Repositorio: _(pegar aquí la URL del repositorio)_

---

## 1. La empresa

**Fundación Mononos** reúne aportes de personas para ayudar a mascotas que necesitan atención veterinaria (cirugías, controles, rehabilitación). Cada mascota tiene una ficha con su historia, una foto, una **meta de recaudación** y el **monto recaudado** hasta el momento.

## 2. Procesos del negocio

```mermaid
flowchart LR
    A["Donante se registra<br/>(/registro/)"] --> B["Inicia sesión<br/>(/login/)"]
    B --> C["Revisa las mascotas<br/>y su avance de recaudación"]
    C --> D["Elige un monto y lo<br/>agrega al carrito"]
    D --> E["Confirma el pago<br/>simulado (débito/crédito)"]
    E --> F["Se registra el Pago y<br/>sube el monto recaudado"]
    F --> G["Consulta<br/>«Mis donaciones»"]
    H["La fundación administra<br/>las fichas de mascotas"] --> C
    H:::api
    classDef api fill:#d9f2e6,stroke:#246246,stroke-width:2px
```

El recuadro verde es el proceso que ahora se entrega como **API REST**: la fundación (o cualquier otro sistema) puede crear, consultar, modificar y eliminar fichas de mascotas, con su foto, mediante peticiones HTTP.

### Análisis de los servicios de datos del proyecto base

| Servicio de la evaluación anterior | ¿Qué entrega? | Decisión |
|---|---|---|
| `listaMascotas` (`/mascotas/`) | Lista de mascotas, en HTML | Se transforma en `GET /api/mascotas/` (JSON) |
| Administración de mascotas (panel `/admin/`) | Alta, edición y baja de fichas, con foto | Se transforma en `POST`, `PUT`, `PATCH` y `DELETE` sobre `/api/mascotas/` |
| Registro, login, carrito, pago e historial | Formularios HTML con sesión del usuario | Siguen en la aplicación web: dependen de la sesión y del carrito |

### Modelo de datos

```mermaid
erDiagram
    MASCOTA ||--o{ DETALLE_DONACION : recibe
    PAGO ||--|{ DETALLE_DONACION : contiene
    DONANTE ||--o{ PAGO : realiza
    MASCOTA {
        int id PK
        string especie
        string nombre
        image imagen
        int edad
        string descripcion
        bigint metaDonacion
        bigint montoRecaudado
        bool activo
    }
    DONANTE {
        int id PK
        string nombre
        string apellido
        string correo
    }
    PAGO {
        int id PK
        datetime fecha
        string metodo_pago
    }
    DETALLE_DONACION {
        int id PK
        bigint monto
    }
```

La API trabaja sobre la tabla **Mascota** (la primera del diagrama, con todos sus campos).

---

## 3. La API

Base: `http://127.0.0.1:8000`

| Método | URL | Qué hace | ¿JWT? | Respuesta correcta | Errores posibles |
|---|---|---|---|---|---|
| POST | `/api/token/` | Entrega `access` y `refresh` a partir de usuario y clave | No | 200 | 401 |
| POST | `/api/token/refresh/` | Entrega un nuevo `access` a partir del `refresh` | No | 200 | 401 |
| GET | `/api/` | Raíz de la API (lista los recursos) | No | 200 | – |
| GET | `/api/mascotas/` | Lista todas las mascotas | No (público) | 200 | – |
| POST | `/api/mascotas/` | Crea una mascota (con o sin imagen) | **Sí** | 201 | 400, 401 |
| GET | `/api/mascotas/{id}/` | Muestra una mascota | No (público) | 200 | 404 |
| PUT | `/api/mascotas/{id}/` | Reemplaza todos los campos | **Sí** | 200 | 400, 401, 404 |
| PATCH | `/api/mascotas/{id}/` | Cambia solo los campos enviados | **Sí** | 200 | 400, 401, 404 |
| DELETE | `/api/mascotas/{id}/` | Elimina la mascota y su imagen | **Sí** | 204 | 401, 404, 409 |

Otros métodos responden `405 Method Not Allowed`. Las URL terminan en `/`.

El CRUD está implementado con un `ModelViewSet` y un `DefaultRouter` (tema «View Sets» de la clase): una sola clase entrega las cinco operaciones.

### Autenticación JWT

Leer es público; crear, modificar y eliminar exige un token JWT (librería `djangorestframework-simplejwt`).

1. Se necesita un usuario de Django. Si no existe: `python manage.py createsuperuser`.
2. Se pide el token con `POST /api/token/` y el cuerpo JSON `{"username": "...", "password": "..."}`. Responde `{"refresh": "...", "access": "..."}`.
3. En las peticiones de escritura se envía el encabezado `Authorization: Bearer <access>`.
4. Sin token (o con uno inválido o vencido), la API responde `401 Unauthorized`. El `access` dura 1 hora; con `POST /api/token/refresh/` y el `refresh` se obtiene uno nuevo.

Para probar desde el navegador (página nativa de DRF) se usa una **sesión** de Django en lugar del token: ver la sección 5.

### Campos

| Campo | Tipo | Obligatorio | Notas |
|---|---|---|---|
| `id` | entero | – | Lo asigna la base de datos (solo lectura) |
| `nombre` | texto (máx. 100) | Sí | Al menos 2 caracteres (se quitan espacios al inicio y al final) |
| `especie` | `perro`, `gato` o `exotico` | No | Por defecto `perro` |
| `edad` | entero | Sí | Entre 0 y 100 |
| `descripcion` | texto (máx. 200) | Sí | |
| `imagen` | archivo de imagen | No | Se envía como `multipart/form-data`. En la respuesta es la URL de la foto |
| `metaDonacion` | entero ≥ 0 | No | Por defecto 0 |
| `montoRecaudado` | entero ≥ 0 | No | Por defecto 0. No puede superar `metaDonacion` (si la meta es mayor que 0) |
| `activo` | verdadero/falso | No | Por defecto `true` |
| `porcentaje_recaudado` | entero 0–100 | – | Calculado por el modelo (solo lectura) |

### Ejemplo de respuesta (`GET /api/mascotas/1/`)

```json
{
  "id": 1,
  "activo": true,
  "porcentaje_recaudado": 0,
  "especie": "perro",
  "nombre": "Bongo",
  "imagen": "http://127.0.0.1:8000/imagenes/imagenes/bongo-demo.jpg",
  "edad": 5,
  "descripcion": "Bongo se recupera de una lesión en una pata. ...",
  "metaDonacion": 180000,
  "montoRecaudado": 0
}
```

### Imagen: dos formas de enviar datos

- **Con imagen:** `multipart/form-data` (en Postman y Bruno, Body → form-data, y el campo `imagen` de tipo *File*).
- **Sin imagen:** JSON. En JSON **no** se envía el campo `imagen` (si se copia el JSON de un GET con la URL de la foto, la API responde 400).

Al reemplazar la imagen con PUT/PATCH, o al eliminar la mascota, el archivo anterior se borra del disco.

### Eliminar una mascota con donaciones

Si la mascota ya recibió donaciones, la base de datos protege esos registros y la API responde **409 Conflict** con un mensaje. En ese caso se puede dejar de recibir aportes con `PATCH {"activo": false}`.

---

## 4. Cómo ejecutarlo

### Requisitos

- Python 3.12 o superior (con Django 5.2 funciona desde Python 3.10).
- **MySQL** funcionando, con usuario `root` y clave `inacap` (los datos que usa `EVA2/settings.py`).

### Paso a paso

**1. Crear la base de datos.** Django crea las tablas, pero la base debe existir. En HeidiSQL, MySQL Workbench o la consola de MySQL:

```sql
CREATE DATABASE IF NOT EXISTS fundacion CHARACTER SET utf8mb4;
```

**2. Entorno virtual e instalación de librerías.** Desde la carpeta del proyecto (donde está `manage.py`):

```bash
# Windows (CMD)
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# Windows (PowerShell): la activación es .\.venv\Scripts\Activate.ps1
#   (si lo bloquea la política de scripts: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned)

# Linux / macOS
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

El entorno está activo cuando la línea de comandos empieza con `(.venv)`.

**3. Crear las tablas:**

```bash
python manage.py migrate
```

La migración `0005` agrega tres mascotas de ejemplo (Bongo, Canela y Lima) con sus fotos, así que la lista no parte vacía.

**4. Crear el usuario con el que se obtiene el token (y se entra a la página nativa de la API):**

```bash
python manage.py createsuperuser
```

**5. Levantar el servidor:**

```bash
python manage.py runserver
```

**6. Abrir:**

- API: <http://127.0.0.1:8000/api/mascotas/>
- Sitio web de la evaluación anterior: <http://127.0.0.1:8000/>
- Panel de administración: <http://127.0.0.1:8000/admin/> (con el usuario del paso 4)

### Pruebas automáticas

```bash
python manage.py test
```

Ejecutan 27 pruebas: listar, crear (JSON e imagen), validaciones, PUT, PATCH, reemplazo y borrado de imagen, JWT (200, 401, refresh), página nativa con sesión, 404, 405 y 409.

---

## 5. Probar con clientes HTTP

El servidor debe estar corriendo (`python manage.py runserver`) y debe existir el usuario del paso 4. Ambas colecciones tienen **9 peticiones** para ejecutar **en orden**: la **0** pide el token JWT y lo guarda; la **3** guarda el `id` que usan las siguientes. Traen pruebas automáticas (códigos de estado y contenido).

| N° | Petición | Resultado esperado |
|---|---|---|
| 0 | Obtener token JWT (POST) | 200 |
| 1 | Listar mascotas (GET, público) | 200 |
| 2 | Crear sin token | 401 |
| 3 | Crear mascota con imagen (POST form-data) | 201 |
| 4 | Ver una mascota (GET por id) | 200 |
| 5 | Actualizar monto e imagen (PATCH form-data) | 200 |
| 6 | Crear con datos inválidos | 400 |
| 7 | Eliminar mascota (DELETE) | 204 |
| 8 | Ver mascota eliminada | 404 |

### Postman

1. *Import* → seleccionar `clientes_http/postman/Fundacion_Mononos_API.postman_collection.json`.
2. En la petición **0. Obtener token JWT**, pestaña *Body*, reemplazar `username` y `password` por los del usuario creado.
3. Ejecutar las peticiones en orden (0 a 8) o con *Run collection*.
4. En las peticiones **3** y **5** (suben imagen), elegir el archivo en Body → form-data → *Select files*: `clientes_http/postman/imagen_prueba_1.jpg` (petición 3) e `imagen_prueba_2.jpg` (petición 5).
   Si Postman responde `Could not send request ... ENOENT ... Postman\files\imagen_prueba_1.jpg`, es porque busca las imágenes en su carpeta de trabajo: volver a elegir el archivo con *Select files* o copiar las imágenes a esa carpeta.

### Thunder Client (extensión de VS Code)

Thunder Client puede importar la misma colección de Postman, así que no hay que armar las peticiones desde cero:

1. Instalar la extensión **Thunder Client** en VS Code.
2. Icono del rayo → pestaña *Collections* → menú (≡) → *Import* → seleccionar `clientes_http/postman/Fundacion_Mononos_API.postman_collection.json`.
3. En la petición **0**, cambiar `username` y `password` por los del usuario creado y enviarla.
4. Copiar el valor de `access` de la respuesta y pegarlo en *Auth → Bearer* de las peticiones 3, 5, 6 y 7 (Thunder no ejecuta los scripts de Postman que guardan el token solos).
5. En las peticiones **3** y **5**, volver a adjuntar `imagen_prueba_1.jpg` e `imagen_prueba_2.jpg` en *Body → Form*. Las peticiones **4**, **5**, **7** y **8** usan el `id` de la mascota creada en la 3: reemplazar `{{mascotaId}}` por ese número.

Las 9 peticiones y los códigos esperados son los de la tabla de arriba.

### Bruno

1. *Open Collection* → seleccionar la carpeta `clientes_http/bruno`.
2. Editar las variables `usuario` y `clave` de la colección (en `collection.bru`, bloque `vars:pre-request`, o en Settings de la colección → Vars).
3. Ejecutar las peticiones en orden (clic derecho sobre la colección → *Run*, o una por una). Las imágenes se cargan solas.

### Página nativa de la API (navegador)

Django REST Framework incluye su propia interfaz web (como en la clase «Probamos las API»), que permite hacer el CRUD completo sin instalar nada:

1. Abrir <http://127.0.0.1:8000/api/mascotas/> (se ve la lista en JSON).
2. Arriba a la derecha, **Log in** → entrar con el usuario del paso 4 (sesión de Django).
3. Abajo aparece el formulario **HTML form** con todos los campos, incluido **Imagen** (*Choose File*): **POST** crea la mascota. Marcar *Activo* si debe quedar activa.
4. Abrir `/api/mascotas/<id>/`: ahí están los botones **PUT** (formulario con datos cargados) y **DELETE**; en *Raw data* también se puede enviar un PATCH en JSON.

Esta página sirve para mostrar el funcionamiento rápido; la verificación formal de la API se hace con Postman y Bruno (autenticación JWT).

---

## 6. Estructura del proyecto

```
EVA4/
├── manage.py
├── requirements.txt          Librerías necesarias
├── EVA2/                     Configuración del proyecto
│   ├── settings.py           (+ rest_framework, REST_FRAMEWORK con JWT y sesión, SIMPLE_JWT, base de datos, imágenes)
│   └── urls.py               (+ /api/token/, /api-auth/ y router /api/mascotas/)
├── mascotasApp/
│   ├── models.py             Mascota, Donante, Pago, DetalleDonacion
│   ├── serializers.py        MascotaSerializer (con validaciones)
│   ├── views.py              Vistas web + MascotaViewSet (API)
│   └── tests.py              Pruebas de la API
├── clientes_http/
│   ├── postman/              Colección de Postman + imágenes de prueba
│   └── bruno/                Colección de Bruno + imágenes de prueba
├── imagenes/                 Imágenes subidas (MEDIA_ROOT)
└── templates/                Páginas de la aplicación web
```

## 7. Subir el proyecto a un repositorio

```bash
git init
git add .
git commit -m "Evaluación 4: API REST de mascotas"
git branch -M main
git remote add origin https://github.com/<usuario>/<repositorio>.git
git push -u origin main
```

El archivo `.gitignore` deja fuera la carpeta `.venv`, que no debe subirse. Luego se pega la URL del repositorio en el enlace de entrega de la asignatura (y en la línea «Repositorio» al inicio de este archivo).

## 8. Alcance y mejoras posibles

- La clave de la base de datos está escrita en `settings.py`, como en la evaluación anterior; en un proyecto real iría en una variable de entorno.
- La lista devuelve todas las mascotas; con muchas fichas convendría agregar paginación y filtros (por ejemplo, por especie).
- Solo se expone la tabla Mascota; las donaciones (carrito, pago e historial) podrían ser el siguiente conjunto de endpoints.
