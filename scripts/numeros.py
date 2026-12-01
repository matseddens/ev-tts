"""Pasa números escritos con cifras a palabras, con las convenciones usuales en Argentina.

Cubre enteros hasta 999.999.999, punto de miles, coma decimal y horas HH:MM.
No resuelve concordancia con el sustantivo («21 pesos», «200 personas»),
ordinales, símbolos de moneda ni fechas con barras.
"""

import re

_SMALL = (
    "cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince "
    "dieciséis diecisiete dieciocho diecinueve veinte veintiuno veintidós veintitrés "
    "veinticuatro veinticinco veintiséis veintisiete veintiocho veintinueve"
).split()
_TENS = {
    3: "treinta", 4: "cuarenta", 5: "cincuenta", 6: "sesenta",
    7: "setenta", 8: "ochenta", 9: "noventa",
}
_HUNDREDS = {
    1: "ciento", 2: "doscientos", 3: "trescientos", 4: "cuatrocientos", 5: "quinientos",
    6: "seiscientos", 7: "setecientos", 8: "ochocientos", 9: "novecientos",
}
MAXIMUM = 999_999_999

_CLOCK = re.compile(r"(?<![\d:])([01]?\d|2[0-3]):([0-5]\d)(?![\d:])")
_NUMBER = re.compile(r"(?:\d{1,3}(?:\.\d{3})+(?!\d)|\d+)(?:,\d+)?")


def _apocope(words: str) -> str:
    """«uno» se acorta antes de «mil» y «millones»."""
    if words.endswith("veintiuno"):
        return words[: -len("veintiuno")] + "veintiún"
    if words.endswith("uno"):
        return words[:-1]
    return words


def number_to_words(number: int) -> str:
    if not 0 <= number <= MAXIMUM:
        raise ValueError(f"número fuera de rango: {number}")
    if number < 30:
        return _SMALL[number]
    if number < 100:
        tens, unit = divmod(number, 10)
        return _TENS[tens] + (f" y {_SMALL[unit]}" if unit else "")
    if number == 100:
        return "cien"
    if number < 1000:
        hundreds, rest = divmod(number, 100)
        head = _HUNDREDS[hundreds]
    elif number < 1_000_000:
        thousands, rest = divmod(number, 1000)
        head = "mil" if thousands == 1 else f"{_apocope(number_to_words(thousands))} mil"
    else:
        millions, rest = divmod(number, 1_000_000)
        head = "un millón" if millions == 1 else f"{_apocope(number_to_words(millions))} millones"
    return f"{head} {number_to_words(rest)}" if rest else head


def _digits(text: str) -> str:
    return " ".join(_SMALL[int(digit)] for digit in text)


def _group(text: str) -> str:
    """Cifras sueltas: con cero inicial se leen de a una."""
    if len(text) > 1 and text.startswith("0"):
        return _digits(text)
    return number_to_words(int(text))


def _replace_number(match: re.Match) -> str:
    integer, _, fraction = match.group().partition(",")
    integer = integer.replace(".", "")
    if int(integer) > MAXIMUM or (fraction and len(fraction) > 9):
        return match.group()
    words = _group(integer)
    return f"{words} coma {_group(fraction)}" if fraction else words


def _replace_clock(match: re.Match) -> str:
    hour, minutes = match.groups()
    words = number_to_words(int(hour))
    return words if minutes == "00" else f"{words} {_group(minutes)}"


def normalize_numbers(text: str) -> str:
    return _NUMBER.sub(_replace_number, _CLOCK.sub(_replace_clock, text))
