from decimal import Decimal, InvalidOperation


def to_decimal(value):
    """Coerce a raw amount (str/int/float/Decimal) from ``request.data`` into ``Decimal``.

    DRF serializers coerce DecimalField input automatically, but a value read directly via
    ``request.data.get(...)`` (bypassing the serializer, e.g. in a custom viewset action)
    stays whatever type the JSON body gave us. Assigning that straight to a model
    DecimalField doesn't raise, but later in-memory arithmetic on it will (``Decimal - str``)
    or worse, silently misbehaves (``int * str`` repeats the string instead of multiplying).

    Raises ``ValueError`` on anything that can't be parsed as a decimal amount.
    """
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError):
        raise ValueError(f'Montant invalide : {value!r}.')
