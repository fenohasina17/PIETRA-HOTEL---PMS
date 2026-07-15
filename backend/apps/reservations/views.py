from django.utils.dateparse import parse_date
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.clients.models import Client
from apps.core.models import Hotel
from apps.core.permissions import FinancialAccess, ReceptionOperations
from apps.core.viewsets import HotelFilterMixin, HotelScopedViewSet
from apps.rooms.models import Room
from apps.rooms.services import RoomTransitionError

from . import services
from .models import Folio, Reservation, Sejour, SessionCaisse
from .serializers import (
    FolioSerializer,
    ReservationSerializer,
    SejourSerializer,
    SessionCaisseSerializer,
)
from .services import ReservationError


class ReservationViewSet(HotelFilterMixin, HotelScopedViewSet):
    queryset = Reservation.objects.select_related('hotel', 'room_type', 'room').all()
    serializer_class = ReservationSerializer
    permission_classes = [ReceptionOperations]
    # Sans cette restriction, un PATCH/PUT brut passerait par le serializer par défaut et
    # changerait room/date_arrivee/date_depart sans passer par reschedule_reservation, donc
    # sans aucune validation métier (chevauchement, type de chambre, hôtel...).
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        qs = super().get_queryset()
        statut = self.request.query_params.get('statut')
        if statut:
            qs = qs.filter(statut=statut)
        date_debut = parse_date(self.request.query_params.get('date_debut', ''))
        date_fin = parse_date(self.request.query_params.get('date_fin', ''))
        if date_debut and date_fin:
            qs = qs.filter(date_arrivee__lt=date_fin, date_depart__gt=date_debut)
        return qs

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            reservation = services.create_reservation(
                hotel=data['hotel'],
                room_type=data['room_type'],
                date_arrivee=data['date_arrivee'],
                date_depart=data['date_depart'],
                client_nom=data['client_nom'],
                nb_adultes=data.get('nb_adultes', 1),
                nb_enfants=data.get('nb_enfants', 0),
                room=data.get('room'),
                client_telephone=data.get('client_telephone', ''),
                client_email=data.get('client_email', ''),
                source=data.get('source') or Reservation.Source.DIRECT,
                notes=data.get('notes', ''),
                client=data.get('client'),
            )
        except ReservationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        output = self.get_serializer(reservation)
        headers = self.get_success_headers(output.data)
        return Response(output.data, status=status.HTTP_201_CREATED, headers=headers)

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        reservation = self.get_object()
        try:
            services.cancel_reservation(reservation, request.user)
        except ReservationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(reservation).data)

    @action(detail=True, methods=['post'], url_path='check-in')
    def check_in(self, request, pk=None):
        reservation = self.get_object()
        room = Room.objects.filter(pk=request.data.get('room')).first()
        if room is None:
            return Response({'detail': 'Chambre introuvable.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            sejour = services.check_in_reservation(reservation, room, request.user)
        except (ReservationError, RoomTransitionError) as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(SejourSerializer(sejour).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def reschedule(self, request, pk=None):
        reservation = self.get_object()
        room = None
        room_id = request.data.get('room')
        if room_id is not None:
            room = Room.objects.filter(pk=room_id).first()
            if room is None:
                return Response({'detail': 'Chambre introuvable.'}, status=status.HTTP_400_BAD_REQUEST)
        date_arrivee = parse_date(request.data.get('date_arrivee') or '')
        date_depart = parse_date(request.data.get('date_depart') or '')
        if date_arrivee is None or date_depart is None:
            return Response(
                {'detail': 'date_arrivee et date_depart (AAAA-MM-JJ) sont requis.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            services.reschedule_reservation(
                reservation, date_arrivee=date_arrivee, date_depart=date_depart, room=room,
            )
        except ReservationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(reservation).data)

    @action(detail=True, methods=['post'])
    def notes(self, request, pk=None):
        reservation = self.get_object()
        services.update_reservation_notes(reservation, notes=request.data.get('notes', ''))
        return Response(self.get_serializer(reservation).data)

    @action(detail=True, methods=['post'], url_path='link-client')
    def link_client(self, request, pk=None):
        reservation = self.get_object()
        client_id = request.data.get('client')
        client = None
        if client_id:
            client = Client.objects.filter(pk=client_id).first()
            if client is None:
                return Response({'detail': 'Client introuvable.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            services.update_reservation_client(reservation, client=client)
        except ReservationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(reservation).data)


class SejourViewSet(HotelFilterMixin, HotelScopedViewSet):
    queryset = Sejour.objects.select_related('hotel', 'room', 'reservation').all()
    serializer_class = SejourSerializer
    permission_classes = [ReceptionOperations]
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        qs = super().get_queryset()
        statut = self.request.query_params.get('statut')
        if statut:
            qs = qs.filter(statut=statut)
        date_debut = parse_date(self.request.query_params.get('date_debut', ''))
        date_fin = parse_date(self.request.query_params.get('date_fin', ''))
        if date_debut and date_fin:
            qs = qs.filter(date_arrivee_reelle__date__lt=date_fin, date_depart_prevue__gt=date_debut)
        return qs

    @action(detail=False, methods=['post'], url_path='walk-in')
    def walk_in(self, request):
        room = Room.objects.filter(pk=request.data.get('room')).first()
        if room is None:
            return Response({'detail': 'Chambre introuvable.'}, status=status.HTTP_400_BAD_REQUEST)
        date_depart_prevue = parse_date(request.data.get('date_depart_prevue') or '')
        if date_depart_prevue is None:
            return Response(
                {'detail': 'date_depart_prevue (YYYY-MM-DD) est requis.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        client_id = request.data.get('client')
        client = Client.objects.filter(pk=client_id).first() if client_id else None
        try:
            sejour = services.check_in_walkin(
                hotel=room.hotel,
                room=room,
                client_nom=request.data.get('client_nom', ''),
                date_depart_prevue=date_depart_prevue,
                user=request.user,
                nb_adultes=request.data.get('nb_adultes', 1),
                nb_enfants=request.data.get('nb_enfants', 0),
                client=client,
            )
        except (ReservationError, RoomTransitionError) as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(sejour).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], url_path='check-out')
    def check_out(self, request, pk=None):
        sejour = self.get_object()
        try:
            services.check_out_sejour(sejour, request.user)
        except (ReservationError, RoomTransitionError) as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(sejour).data)

    @action(detail=True, methods=['post'])
    def reschedule(self, request, pk=None):
        sejour = self.get_object()
        date_depart_prevue = parse_date(request.data.get('date_depart_prevue') or '')
        if date_depart_prevue is None:
            return Response(
                {'detail': 'date_depart_prevue (AAAA-MM-JJ) est requis.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            services.reschedule_sejour_dates(sejour, date_depart_prevue=date_depart_prevue)
        except ReservationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(sejour).data)

    @action(detail=True, methods=['post'], url_path='reassign-room')
    def reassign_room(self, request, pk=None):
        sejour = self.get_object()
        new_room = Room.objects.filter(pk=request.data.get('room')).first()
        if new_room is None:
            return Response({'detail': 'Chambre introuvable.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            services.reassign_sejour_room(sejour, new_room, request.user)
        except (ReservationError, RoomTransitionError) as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(sejour).data)

    @action(detail=True, methods=['post'])
    def notes(self, request, pk=None):
        sejour = self.get_object()
        services.update_sejour_notes(sejour, notes=request.data.get('notes', ''))
        return Response(self.get_serializer(sejour).data)

    @action(detail=True, methods=['post'], url_path='link-client')
    def link_client(self, request, pk=None):
        sejour = self.get_object()
        client_id = request.data.get('client')
        client = None
        if client_id:
            client = Client.objects.filter(pk=client_id).first()
            if client is None:
                return Response({'detail': 'Client introuvable.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            services.update_sejour_client(sejour, client=client)
        except ReservationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(sejour).data)


class FolioViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = (
        Folio.objects.select_related('hotel', 'sejour').prefetch_related('lignes', 'paiements').all()
    )
    serializer_class = FolioSerializer
    permission_classes = [FinancialAccess]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.hotel_id:
            qs = qs.filter(hotel_id=user.hotel_id)
        params = self.request.query_params
        sejour_id = params.get('sejour')
        if sejour_id:
            qs = qs.filter(sejour_id=sejour_id)
        hotel_id = params.get('hotel')
        if hotel_id:
            qs = qs.filter(hotel_id=hotel_id)
        if params.get('comptant', '').lower() in ('true', '1'):
            qs = qs.filter(sejour__isnull=True)
        return qs

    @action(detail=False, methods=['post'])
    def comptant(self, request):
        hotel = Hotel.objects.filter(pk=request.data.get('hotel')).first()
        if hotel is None:
            return Response({'detail': 'hotel est requis.'}, status=status.HTTP_400_BAD_REQUEST)
        client_id = request.data.get('client')
        client = Client.objects.filter(pk=client_id).first() if client_id else None
        try:
            folio = services.open_folio_comptant(
                hotel=hotel, client_nom=request.data.get('client_nom', ''), user=request.user,
                client=client,
            )
        except ReservationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(folio).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def cloturer(self, request, pk=None):
        folio = self.get_object()
        try:
            services.cloturer_folio_comptant(folio, user=request.user)
        except ReservationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(folio).data)

    @action(detail=True, methods=['post'], url_path='add-line')
    def add_line(self, request, pk=None):
        folio = self.get_object()
        try:
            services.add_folio_line(
                folio,
                type=request.data.get('type', 'DIVERS'),
                libelle=request.data.get('libelle', ''),
                montant_unitaire=request.data.get('montant_unitaire'),
                quantite=request.data.get('quantite', 1),
                user=request.user,
            )
        except ReservationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(folio).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], url_path='add-payment')
    def add_payment(self, request, pk=None):
        folio = self.get_object()
        try:
            services.add_payment(
                folio,
                montant=request.data.get('montant'),
                mode_paiement=request.data.get('mode_paiement'),
                user=request.user,
                notes=request.data.get('notes', ''),
            )
        except ReservationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(folio).data, status=status.HTTP_201_CREATED)


class SessionCaisseViewSet(HotelFilterMixin, HotelScopedViewSet):
    queryset = SessionCaisse.objects.select_related('hotel', 'caissier').all()
    serializer_class = SessionCaisseSerializer
    permission_classes = [FinancialAccess]

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params
        for field in ('statut', 'caissier'):
            value = params.get(field)
            if value:
                qs = qs.filter(**{field: value})
        return qs

    def create(self, request, *args, **kwargs):
        hotel_id = request.data.get('hotel') or request.user.hotel_id
        hotel = Hotel.objects.filter(pk=hotel_id).first()
        if hotel is None:
            return Response({'detail': 'hotel est requis.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            session = services.open_session(
                hotel=hotel,
                caissier=request.user,
                fond_ouverture=request.data.get('fond_ouverture', 0),
            )
        except ReservationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        output = self.get_serializer(session)
        headers = self.get_success_headers(output.data)
        return Response(output.data, status=status.HTTP_201_CREATED, headers=headers)

    @action(detail=True, methods=['post'])
    def close(self, request, pk=None):
        session = self.get_object()
        try:
            services.close_session(
                session, fond_cloture_declare=request.data.get('fond_cloture_declare'),
            )
        except ReservationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(session).data)
