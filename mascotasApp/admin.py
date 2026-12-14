from django.contrib import admin
from .models import Mascota

class adminMascota(admin.ModelAdmin):
    list_display = ["especie", "nombre", "imagen", "edad", "descripcion" ]

    def delete_queryset(self, request, queryset):
        for mascota in queryset:
            mascota.delete()


# Register your models here.
admin.site.register(Mascota, adminMascota)

