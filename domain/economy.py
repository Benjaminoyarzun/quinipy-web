from decimal import Decimal, InvalidOperation, localcontext


def parse_positive_amount(value: str | Decimal, *, allow_zero: bool = False) -> Decimal:
    try:
        text = str(value).strip()
        if "," in text:
            if "." in text or text.count(",") != 1:
                raise InvalidOperation
            text = text.replace(",", ".")
        amount = Decimal(text)
    except (InvalidOperation, ValueError):
        raise ValueError("Ingrese un importe decimal válido.") from None

    if not amount.is_finite() or amount < 0 or (amount == 0 and not allow_zero):
        qualifier = "no negativo" if allow_zero else "mayor que cero"
        raise ValueError(f"El importe debe ser {qualifier}.")
    return amount


def multiply_amount(amount: Decimal, multiplier: int) -> Decimal:
    if multiplier < 0:
        raise ValueError("El multiplicador debe ser no negativo.")
    digits = len(amount.as_tuple().digits) + len(str(max(multiplier, 1))) + 1
    with localcontext() as context:
        context.prec = max(context.prec, digits)
        return amount * multiplier


def sum_amounts(amounts: list[Decimal]) -> Decimal:
    if not amounts:
        return Decimal("0")
    nonzero = [amount for amount in amounts if amount]
    if not nonzero:
        return Decimal("0")
    highest_place = max(amount.adjusted() for amount in nonzero)
    lowest_place = min(amount.as_tuple().exponent for amount in amounts)
    precision = highest_place - lowest_place + len(str(len(amounts))) + 2
    with localcontext() as context:
        context.prec = max(context.prec, precision)
        return sum(amounts, Decimal("0"))

