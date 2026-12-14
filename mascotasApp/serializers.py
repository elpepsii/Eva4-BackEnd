from rest_framework import serializers
from .models import Mascota


class MascotaSerializer(serializers.ModelSerializer):
    activo = serializers.BooleanField(default=True)
    porcentaje_recaudado = serializers.IntegerField(read_only=True)

    class Meta:
        model = Mascota
        fields = '__all__'

    def validate_nombre(self, value):
        if len(value.strip()) < 2:
            raise serializers.ValidationError("El nombre debe tener al menos 2 caracteres.")
        return value.strip()

    def validate_edad(self, value):
        if value > 100:
            raise serializers.ValidationError("La edad no puede superar los 100 años.")
        return value

    def validate(self, data):
        meta = data.get('metaDonacion', getattr(self.instance, 'metaDonacion', 0))
        recaudado = data.get('montoRecaudado', getattr(self.instance, 'montoRecaudado', 0))
        if meta > 0 and recaudado > meta:
            raise serializers.ValidationError(
                {"montoRecaudado": "El monto recaudado no puede superar la meta de donación."}
            )
        return data