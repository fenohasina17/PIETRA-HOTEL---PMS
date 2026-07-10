from rest_framework import serializers

from .models import Hotel, HotelFeature, User


class HotelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Hotel
        fields = [
            'id', 'code', 'nom', 'ville', 'categorie_etoiles', 'adresse',
            'devise_defaut', 'fuseau_horaire',
        ]


class HotelFeatureSerializer(serializers.ModelSerializer):
    class Meta:
        model = HotelFeature
        fields = ['id', 'hotel', 'module', 'actif']


class UserSerializer(serializers.ModelSerializer):
    hotel = HotelSerializer(read_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'role', 'hotel']
