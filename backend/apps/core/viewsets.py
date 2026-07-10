from rest_framework import viewsets


class HotelScopedViewSet(viewsets.ModelViewSet):
    """ModelViewSet for models exposing a ``for_user`` queryset method (see HotelScopedQuerySet).

    Restricts results to the requesting user's hotel, unless the user has no
    hotel assigned (group/direction-level account), in which case all hotels are visible.
    """

    def get_queryset(self):
        return super().get_queryset().for_user(self.request.user)


class HotelFilterMixin:
    """Adds ``?hotel=<id>`` filtering, for models with a direct ``hotel`` FK.

    Lets a direction/multi-hotel account (no ``hotel_id`` of their own, so not scoped by
    HotelScopedViewSet) narrow down to the hotel currently selected in the frontend.
    """

    def get_queryset(self):
        qs = super().get_queryset()
        hotel_id = self.request.query_params.get('hotel')
        if hotel_id:
            qs = qs.filter(hotel_id=hotel_id)
        return qs
