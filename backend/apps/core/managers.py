from django.db import models


class HotelScopedQuerySet(models.QuerySet):
    """Queryset for any model with a ``hotel`` FK, filterable by the requesting user's hotel.

    A user with ``hotel_id`` set only ever sees their own hotel's rows; a user with
    ``hotel_id=None`` (group/direction-level account) sees every hotel.
    """

    def for_user(self, user):
        if getattr(user, 'hotel_id', None) is None:
            return self
        return self.filter(hotel_id=user.hotel_id)
