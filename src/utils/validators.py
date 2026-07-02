import re


PHONE_PATTERN = re.compile(r"^\+998\d{9}$")
PRICE_PATTERN = re.compile(r"^\d{1,15}(\.\d{1,2})?$")


def validate_phone(phone: str) -> bool:
    return bool(PHONE_PATTERN.match(phone.strip()))


def validate_price(price: str) -> bool:
    return bool(PRICE_PATTERN.match(price.strip()))


def validate_positive_int(value: str) -> bool:
    try:
        val = int(value)
        return val > 0
    except ValueError:
        return False


def sanitize_text(text: str) -> str:
    import html
    return html.escape(text.strip())
