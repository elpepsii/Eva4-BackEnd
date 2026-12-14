from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone

# Create your models here.
class Mascota(models.Model):
    id = models.AutoField(primary_key=True)
    class EspecieChoices(models.TextChoices):
        PERRO = 'perro','Perro'
        GATO = 'gato','Gato'
        EXOTICOS = 'exotico', 'Exótico'
    especie = models.CharField(
        max_length=100, choices=EspecieChoices.choices, default=EspecieChoices.PERRO
    )
    nombre = models.CharField(max_length=100, verbose_name='Nombre')
    imagen = models.ImageField(upload_to='imagenes/', verbose_name='Imagen', null=True, blank=True)
    edad = models.PositiveIntegerField(verbose_name='Edad')
    descripcion = models.CharField(max_length=200, verbose_name='Descripción')
    metaDonacion = models.PositiveBigIntegerField(default=0, verbose_name='Total a recaudar')
    montoRecaudado = models.PositiveBigIntegerField(default=0, verbose_name='Monto Recaudado')
    activo = models.BooleanField(default=True)

    def porcentaje_recaudado(self):
        if not self.metaDonacion:
            return 0
        return min(100, self.montoRecaudado * 100 // self.metaDonacion)

    def __str__(self):
        fila = 'Especie: ' + self.especie + ' - Nombre:' +self.nombre
        return fila

    def delete(self, using=None, keep_parents=False):
        imagen = self.imagen
        resultado = super().delete(using=using, keep_parents=keep_parents)
        if imagen:
            imagen.storage.delete(imagen.name)
        return resultado

class Donante(models.Model):
    id = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=40, verbose_name='Nombre')
    apellido = models.CharField(max_length=40, verbose_name='Apellido')

    correo = models.EmailField(blank=True)
    usuario = models.OneToOneField(User, on_delete=models.PROTECT, null=True, blank=True)

class Pago(models.Model):
    donante = models.ForeignKey(Donante, on_delete=models.PROTECT, null=True, blank=True)
    fecha = models.DateTimeField(default=timezone.now, editable=False)
    id = models.AutoField(primary_key=True)
    class Metodo_pago(models.TextChoices):
        DEBITO = 'debito','Débito'
        CREDITO = 'credito','Crédito'
    metodo_pago = models.CharField(max_length=20, choices=Metodo_pago.choices, default=Metodo_pago.DEBITO)


class DetalleDonacion(models.Model):
    pago = models.ForeignKey(Pago, on_delete=models.CASCADE, related_name="detalles")
    mascota = models.ForeignKey(Mascota, on_delete=models.PROTECT)
    monto = models.PositiveBigIntegerField(verbose_name="Monto aportado")
