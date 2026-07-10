from django.core.management.base import BaseCommand
from django.db import transaction

from apps.core.models import Hotel, HotelFeature, Role, User
from apps.rooms.models import Room, RoomType

DEMO_PASSWORD = 'Pietra2026!'

HOTELS = [
    {
        'code': Hotel.Code.ANALAKELY,
        'nom': 'Pietra Hotel Analakely',
        'ville': 'Antananarivo',
        'categorie_etoiles': 3,
        'features': [HotelFeature.Module.RESTAURANT, HotelFeature.Module.SALLE_SPORT],
        'room_types': [
            ('STD', 'Standard', 2, 0, 80000),
            ('SUP', 'Supérieure', 2, 1, 110000),
            ('STE', 'Suite', 2, 2, 160000),
        ],
    },
    {
        'code': Hotel.Code.AMBALAKOSOA,
        'nom': 'Pietra Hotel Ambalakosoa',
        'ville': 'Fianarantsoa',
        'categorie_etoiles': 3,
        'features': [
            HotelFeature.Module.RESTAURANT, HotelFeature.Module.BOUTIQUE,
            HotelFeature.Module.PISCINE, HotelFeature.Module.SPA,
            HotelFeature.Module.HAMMAM, HotelFeature.Module.MASSAGE,
        ],
        'room_types': [
            ('STD', 'Standard', 2, 0, 90000),
            ('BGL', 'Bungalow', 2, 2, 140000),
            ('STE', 'Suite', 2, 2, 190000),
        ],
    },
    {
        'code': Hotel.Code.MAJUNGA,
        'nom': 'Pietra Hotel Majunga',
        'ville': 'Majunga',
        'categorie_etoiles': None,
        'features': [HotelFeature.Module.RESTAURANT],
        'room_types': [
            ('STD', 'Standard', 2, 0, 50000),
            ('SUP', 'Supérieure', 2, 1, 70000),
        ],
    },
]

STAFF_ROLES = [Role.RECEPTION, Role.GOUVERNANTE, Role.FEMME_DE_CHAMBRE, Role.TECHNICIEN]


class Command(BaseCommand):
    help = (
        "Seed de données de démo : les 3 hôtels PIETRA HOTEL, leurs modules, quelques types de "
        "chambre et chambres, et un compte par rôle pour tester l'application."
    )

    @transaction.atomic
    def handle(self, *args, **options):
        for spec in HOTELS:
            hotel, created = Hotel.objects.get_or_create(
                code=spec['code'],
                defaults={
                    'nom': spec['nom'],
                    'ville': spec['ville'],
                    'categorie_etoiles': spec['categorie_etoiles'],
                },
            )
            self.stdout.write(f"{'Créé' if created else 'Existant'} : {hotel}")

            for module in spec['features']:
                HotelFeature.objects.get_or_create(hotel=hotel, module=module)

            room_types = {}
            for code, nom, cap_adulte, cap_enfant, prix_nuit in spec['room_types']:
                room_type, _ = RoomType.objects.get_or_create(
                    hotel=hotel, code=code,
                    defaults={
                        'nom': nom, 'capacite_adulte': cap_adulte, 'capacite_enfant': cap_enfant,
                        'prix_nuit': prix_nuit,
                    },
                )
                room_types[code] = room_type

            type_cycle = list(room_types.values())
            for i, (etage, numero) in enumerate(
                [(str(e), f'{e}0{n}') for e in (1, 2) for n in (1, 2, 3)]
            ):
                Room.objects.get_or_create(
                    hotel=hotel, numero=numero,
                    defaults={'etage': etage, 'room_type': type_cycle[i % len(type_cycle)]},
                )

            for role in STAFF_ROLES:
                username = f'{hotel.code.lower()}_{role.lower()}'
                if not User.objects.filter(username=username).exists():
                    User.objects.create_user(
                        username=username, password=DEMO_PASSWORD, hotel=hotel, role=role,
                    )

        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser(
                username='admin', email='', password=DEMO_PASSWORD, role=Role.ADMIN,
            )

        self.stdout.write(self.style.SUCCESS(
            f"Seed terminé. Mot de passe de démo pour tous les comptes : {DEMO_PASSWORD}"
        ))
