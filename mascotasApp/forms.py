from django import forms
from .models import Pago

class RegistroDonanteForm(forms.Form):
    nombre = forms.CharField(max_length=40)
    apellido = forms.CharField(max_length=40)
    correo = forms.EmailField(max_length=150)
    contrasena = forms.CharField(
        label="Contraseña", min_length=7, max_length=128, widget=forms.PasswordInput
    )


class AporteForm(forms.Form):
    monto = forms.IntegerField(min_value=1, max_value=10_000_000, label="Monto en pesos")


class PagoForm(forms.Form):
    metodo_pago = forms.ChoiceField(choices=Pago.Metodo_pago.choices, label="Método de pago")
