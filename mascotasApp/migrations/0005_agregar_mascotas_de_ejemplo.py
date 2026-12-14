from django.db import migrations


def agregar_mascotas(apps, schema_editor):
    Mascota = apps.get_model("mascotasApp", "Mascota")
    mascotas = Mascota.objects.using(schema_editor.connection.alias)
    casos = [
        {
            "nombre": "Bongo",
            "especie": "perro",
            "edad": 5,
            "descripcion": (
                "Bongo se recupera de una lesión en una pata. La campaña ayuda a "
                "cubrir sus controles y sesiones de rehabilitación."
            ),
            "imagen": "imagenes/bongo-demo.jpg",
            "metaDonacion": 180000,
        },
        {
            "nombre": "Canela",
            "especie": "gato",
            "edad": 4,
            "descripcion": (
                "Canela necesita una evaluación dental y exámenes previos a su "
                "tratamiento. Los aportes se destinan a esa atención."
            ),
            "imagen": "imagenes/canela-demo.jpg",
            "metaDonacion": 145000,
        },
        {
            "nombre": "Lima",
            "especie": "exotico",
            "edad": 3,
            "descripcion": (
                "Lima es una cotorra que necesita una consulta especializada y "
                "controles por una lesión en el ala."
            ),
            "imagen": "imagenes/lima-demo.jpg",
            "metaDonacion": 95000,
        },
    ]
    for caso in casos:
        nombre = caso.pop("nombre")
        especie = caso.pop("especie")
        mascotas.get_or_create(nombre=nombre, especie=especie, defaults=caso)


class Migration(migrations.Migration):
    dependencies = [
        ("mascotasApp", "0004_ajustar_especies"),
    ]

    operations = [
        migrations.RunPython(agregar_mascotas, migrations.RunPython.noop),
    ]
