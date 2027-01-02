from .dates import days_in_month

def prorate(price: int, start, end) -> int:
    """Доля месячной цены за дни [start, end) внутри одного месяца, округление до копейки вниз."""
    days = (end - start).days + 1
    return price * days // 30
