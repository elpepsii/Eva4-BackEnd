import io
import os
import shutil
import tempfile

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from .models import DetalleDonacion, Donante, Mascota, Pago

# Las imágenes que se suben en las pruebas se guardan en una carpeta temporal, para no ensuciar la carpeta "imagenes" del proyecto.
CARPETA_TEMPORAL = tempfile.mkdtemp()


def crear_imagen(nombre="foto.jpg", color="green"):
    """Devuelve una imagen JPG pequeña, lista para enviarla como archivo."""
    buffer = io.BytesIO()
    Image.new("RGB", (40, 40), color).save(buffer, "JPEG")
    return SimpleUploadedFile(nombre, buffer.getvalue(), content_type="image/jpeg")


@override_settings(MEDIA_ROOT=CARPETA_TEMPORAL)
class MascotaApiTests(APITestCase):

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(CARPETA_TEMPORAL, ignore_errors=True)

    def setUp(self):
        self.usuario = User.objects.create_user(username="admin_test", password="password123")
        respuesta = self.client.post(
            "/api/token/", {"username": "admin_test", "password": "password123"}, format="json"
        )
        self.token = respuesta.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")

        self.mascota = Mascota.objects.create(
            nombre="Toby", especie="perro", edad=5, descripcion="Necesita control",
            metaDonacion=100000, imagen=crear_imagen("toby.jpg"),
        )
        self.url_lista = "/api/mascotas/"
        self.url_detalle = f"/api/mascotas/{self.mascota.pk}/"

    # --- SEGURIDAD / AUTH JWT ---------------------------------------------
    def test_crear_sin_token_da_401(self):
        self.client.credentials() 
        datos = {"nombre": "Nube", "especie": "gato", "edad": 2, "descripcion": "Sin auth"}
        respuesta = self.client.post(self.url_lista, datos, format="json")
        self.assertEqual(respuesta.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_listar_sin_token_es_publico(self):
        self.client.credentials()
        respuesta = self.client.get(self.url_lista)
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)

    def test_eliminar_sin_token_da_401(self):
        self.client.credentials()
        respuesta = self.client.delete(self.url_detalle)
        self.assertEqual(respuesta.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertTrue(Mascota.objects.filter(pk=self.mascota.pk).exists())

    def test_obtener_token_jwt_con_usuario_y_clave(self):
        self.client.credentials()
        datos = {"username": "admin_test", "password": "password123"}
        respuesta = self.client.post("/api/token/", datos, format="json")
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertIn("access", respuesta.data)
        self.assertIn("refresh", respuesta.data)

    def test_token_con_clave_incorrecta_da_401(self):
        self.client.credentials()
        datos = {"username": "admin_test", "password": "incorrecta"}
        respuesta = self.client.post("/api/token/", datos, format="json")
        self.assertEqual(respuesta.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_entrega_un_nuevo_access(self):
        self.client.credentials()
        datos = {"username": "admin_test", "password": "password123"}
        refresh = self.client.post("/api/token/", datos, format="json").data["refresh"]
        respuesta = self.client.post("/api/token/refresh/", {"refresh": refresh}, format="json")
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertIn("access", respuesta.data)

    def test_token_invalido_da_401(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer token.falso.123")
        respuesta = self.client.get(self.url_lista)
        self.assertEqual(respuesta.status_code, status.HTTP_401_UNAUTHORIZED)

    # --- PÁGINA NATIVA DE DRF (Browsable API, con sesión) -------------------
    def test_pagina_nativa_muestra_formulario_html_con_imagen(self):
        self.client.credentials()
        self.client.login(username="admin_test", password="password123")
        respuesta = self.client.get(self.url_lista, HTTP_ACCEPT="text/html")
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        html = respuesta.content.decode()
        self.assertIn('name="imagen"', html)       # campo para subir la imagen
        self.assertIn('type="file"', html)

    def test_pagina_nativa_permite_crear_con_sesion(self):
        self.client.credentials()
        self.client.login(username="admin_test", password="password123")
        datos = {"nombre": "Luna", "especie": "gato", "edad": 1, "descripcion": "Desde el navegador",
                 "imagen": crear_imagen("luna.jpg")}
        respuesta = self.client.post(self.url_lista, datos, format="multipart")
        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)

    def test_raiz_de_la_api_lista_el_recurso(self):
        respuesta = self.client.get("/api/")
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertIn("mascotas", respuesta.data)

    # --- VALIDACIONES DEL SERIALIZER ----------------------------------------
    def test_nombre_muy_corto_da_400(self):
        datos = {"nombre": " A ", "especie": "gato", "edad": 2, "descripcion": "d"}
        respuesta = self.client.post(self.url_lista, datos, format="json")
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("nombre", respuesta.data)

    def test_edad_sobre_100_da_400(self):
        datos = {"nombre": "Viejo", "especie": "perro", "edad": 105, "descripcion": "d"}
        respuesta = self.client.post(self.url_lista, datos, format="json")
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("edad", respuesta.data)

    def test_monto_recaudado_mayor_que_la_meta_da_400(self):
        respuesta = self.client.patch(self.url_detalle, {"montoRecaudado": 200000}, format="json")
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("montoRecaudado", respuesta.data)

    # --- READ ---------------------------------------------------------------
    def test_listar_mascotas(self):
        respuesta = self.client.get(self.url_lista)
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        nombres = [m["nombre"] for m in respuesta.data]
        self.assertIn("Toby", nombres)

    def test_detalle_incluye_url_de_imagen_y_porcentaje(self):
        self.mascota.montoRecaudado = 25000
        self.mascota.save()
        respuesta = self.client.get(self.url_detalle)
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertTrue(respuesta.data["imagen"].startswith("http://testserver/"))
        self.assertEqual(respuesta.data["porcentaje_recaudado"], 25)

    def test_detalle_de_mascota_inexistente_da_404(self):
        respuesta = self.client.get("/api/mascotas/99999/")
        self.assertEqual(respuesta.status_code, status.HTTP_404_NOT_FOUND)

    # --- CREATE -------------------------------------------------------------
    def test_crear_mascota_con_json(self):
        datos = {"nombre": "Nube", "especie": "gato", "edad": 2,
                 "descripcion": "Gata rescatada", "metaDonacion": 50000}
        respuesta = self.client.post(self.url_lista, datos, format="json")
        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Mascota.objects.filter(nombre="Nube", activo=True).exists())

    def test_crear_mascota_con_imagen_multipart(self):
        datos = {"nombre": "Rocky", "especie": "perro", "edad": 3,
                 "descripcion": "Con foto", "imagen": crear_imagen("rocky.jpg")}
        respuesta = self.client.post(self.url_lista, datos, format="multipart")
        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        mascota = Mascota.objects.get(pk=respuesta.data["id"])
        self.assertTrue(mascota.activo)  # sin enviar "activo" queda activa
        self.assertTrue(os.path.exists(mascota.imagen.path))

    def test_crear_mascota_invalida_da_400(self):
        datos = {"nombre": "X", "especie": "dragon", "edad": -1, "descripcion": "d"}
        respuesta = self.client.post(self.url_lista, datos, format="json")
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("especie", respuesta.data)
        self.assertIn("edad", respuesta.data)

    def test_subir_archivo_que_no_es_imagen_da_400(self):
        texto = SimpleUploadedFile("nota.txt", b"hola", content_type="text/plain")
        datos = {"nombre": "Z", "especie": "gato", "edad": 1,
                 "descripcion": "d", "imagen": texto}
        respuesta = self.client.post(self.url_lista, datos, format="multipart")
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("imagen", respuesta.data)

    # --- UPDATE -------------------------------------------------------------
    def test_put_reemplaza_los_campos(self):
        datos = {"nombre": "Toby II", "especie": "gato", "edad": 6,
                 "descripcion": "Actualizado", "metaDonacion": 90000}
        respuesta = self.client.put(self.url_detalle, datos, format="json")
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.mascota.refresh_from_db()
        self.assertEqual(self.mascota.nombre, "Toby II")
        self.assertEqual(self.mascota.especie, "gato")

    def test_put_incompleto_da_400(self):
        respuesta = self.client.put(self.url_detalle, {"nombre": "Solo nombre"}, format="json")
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_patch_cambia_solo_lo_enviado(self):
        respuesta = self.client.patch(self.url_detalle, {"montoRecaudado": 40000}, format="json")
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.mascota.refresh_from_db()
        self.assertEqual(self.mascota.montoRecaudado, 40000)
        self.assertEqual(self.mascota.nombre, "Toby")

    def test_patch_con_imagen_nueva_borra_la_anterior(self):
        ruta_anterior = self.mascota.imagen.path
        self.assertTrue(os.path.exists(ruta_anterior))
        respuesta = self.client.patch(
            self.url_detalle, {"imagen": crear_imagen("nueva.jpg", "red")}, format="multipart"
        )
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.mascota.refresh_from_db()
        self.assertTrue(os.path.exists(self.mascota.imagen.path))
        self.assertFalse(os.path.exists(ruta_anterior))

    # --- DELETE -------------------------------------------------------------
    def test_delete_elimina_la_mascota_y_su_imagen(self):
        ruta = self.mascota.imagen.path
        respuesta = self.client.delete(self.url_detalle)
        self.assertEqual(respuesta.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Mascota.objects.filter(pk=self.mascota.pk).exists())
        self.assertFalse(os.path.exists(ruta))

    def test_delete_de_mascota_con_donaciones_da_409(self):
        donante = Donante.objects.create(nombre="Ana", apellido="Pérez")
        pago = Pago.objects.create(donante=donante)
        DetalleDonacion.objects.create(pago=pago, mascota=self.mascota, monto=5000)
        respuesta = self.client.delete(self.url_detalle)
        self.assertEqual(respuesta.status_code, status.HTTP_409_CONFLICT)
        self.assertTrue(Mascota.objects.filter(pk=self.mascota.pk).exists())
        self.assertTrue(os.path.exists(self.mascota.imagen.path))

    # --- Métodos no permitidos ----------------------------------------------
    def test_metodos_no_permitidos_dan_405(self):
        self.assertEqual(self.client.delete(self.url_lista).status_code,
                         status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(self.client.post(self.url_detalle, {}, format="json").status_code,
                         status.HTTP_405_METHOD_NOT_ALLOWED)
