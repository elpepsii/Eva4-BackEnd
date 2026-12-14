from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.shortcuts import get_object_or_404, render, redirect
from django.http import HttpResponseNotAllowed
from rest_framework import status, viewsets
from rest_framework.response import Response
from .models import DetalleDonacion, Donante, Mascota, Pago
from .forms import AporteForm, PagoForm, RegistroDonanteForm
from .serializers import MascotaSerializer

# Create your views here.

def inicio(request):
    return render(request, 'paginas/inicio.html')

@login_required
def nosotros(request):
    return render(request, 'paginas/nosotros.html')

@login_required
def listaMascotas(request):
    mascotas = Mascota.objects.all()
    data = {'mascotas': mascotas}
    return render(request, 'mascotas/index.html', data)

def registrarDonante(request):
    formulario = RegistroDonanteForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and formulario.is_valid():
        datos = formulario.cleaned_data
        correo = datos["correo"].lower()
        try:
            with transaction.atomic():
                usuario = User.objects.create_user(
                    username=correo, email=correo, password=datos["contrasena"]
                )
                Donante.objects.create(
                    usuario=usuario, correo=correo, nombre=datos["nombre"],
                    apellido=datos["apellido"],
                )
        except IntegrityError:
            if not User.objects.filter(username=correo).exists():
                raise
            formulario.add_error("correo", "Este correo ya está registrado.")
        else:
            return redirect("login")
    return render(request, "donaciones/formulario.html", {
        "titulo_formulario": "Registro de donante", "formulario": formulario,
    })


@login_required
def agregarAporte(request, id):
    get_object_or_404(Donante, usuario=request.user)
    mascota = get_object_or_404(Mascota, pk=id, activo=True)
    formulario = AporteForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and formulario.is_valid():
        carrito = request.session.get("carrito", {})
        clave = str(mascota.pk)
        monto = carrito.get(clave, 0) + formulario.cleaned_data["monto"]
        if monto <= 10_000_000:
            carrito[clave] = monto
            request.session["carrito"] = carrito
            return redirect("carrito")
        formulario.add_error("monto", "El aporte por mascota admite hasta $10.000.000.")
    return render(request, "donaciones/formulario.html", {
        "titulo_formulario": f"Aportar a {mascota.nombre}", "formulario": formulario,
    })


@login_required
def quitarAporte(request, id):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    get_object_or_404(Donante, usuario=request.user)
    carrito = request.session.get("carrito", {})
    carrito.pop(str(id), None)
    request.session["carrito"] = carrito
    return redirect("carrito")


@login_required
def verCarrito(request):
    donante = get_object_or_404(Donante, usuario=request.user)
    carrito = request.session.get("carrito", {})
    formulario = PagoForm(request.POST if request.method == "POST" else None)
    mascotas = Mascota.objects.filter(pk__in=carrito).order_by("pk")
    lineas = [(mascota, carrito[str(mascota.pk)]) for mascota in mascotas]

    if request.method == "POST" and formulario.is_valid():
        with transaction.atomic():
            disponibles = list(mascotas.filter(activo=True).select_for_update())
            if not carrito:
                formulario.add_error(None, "Agrega al menos un aporte.")
            elif len(disponibles) != len(carrito):
                formulario.add_error(None, "Hay mascotas que ya no reciben aportes. Quítalas del carrito.")
            else:
                pago = Pago.objects.create(
                    donante=donante, metodo_pago=formulario.cleaned_data["metodo_pago"]
                )
                for mascota in disponibles:
                    monto = carrito[str(mascota.pk)]
                    DetalleDonacion.objects.create(pago=pago, mascota=mascota, monto=monto)
                    mascota.montoRecaudado += monto
                    mascota.save(update_fields=["montoRecaudado"])

        if not formulario.errors:
            request.session.pop("carrito", None)
            return redirect("historial")

    faltantes = [int(clave) for clave in carrito if all(str(m.pk) != clave for m, _ in lineas)]
    return render(request, "donaciones/carrito.html", {
        "lineas": lineas, "faltantes": faltantes,
        "total": sum(monto for _, monto in lineas), "formulario": formulario,
    })


@login_required
def historial(request):
    donante = get_object_or_404(Donante, usuario=request.user)
    pagos = Pago.objects.filter(donante=donante).prefetch_related("detalles__mascota")
    filas = []
    for pago in pagos.order_by("-fecha", "-pk"):
        total = 0
        for detalle in pago.detalles.all():
            total += detalle.monto
        filas.append((pago, total))
    return render(request, "donaciones/historial.html", {"filas": filas})


#   GET    /api/mascotas/  -> list    POST   /api/mascotas/        -> create
#   GET    /api/mascotas/(pk de la mascota)/   -> retrieve        PUT    /api/mascotas/<pk>/   -> update
#   PATCH  /api/mascotas/(pk de la mascota)/   -> partial_update  DELETE /api/mascotas/<pk>/   -> destroy


class MascotaViewSet(viewsets.ModelViewSet):
    queryset = Mascota.objects.all()
    serializer_class = MascotaSerializer

    def perform_update(self, serializer):
        imagen_anterior = serializer.instance.imagen
        mascota = serializer.save()
        if imagen_anterior and imagen_anterior.name != mascota.imagen.name:
            imagen_anterior.storage.delete(imagen_anterior.name)

    def destroy(self, request, *args, **kwargs):
        mascota = self.get_object()
        try:
            mascota.delete()
        except ProtectedError:
            return Response(
                {'detalle': 'No se puede eliminar: la mascota tiene donaciones registradas. '
                            'Puedes desactivarla con PATCH {"activo": false}.'},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)
