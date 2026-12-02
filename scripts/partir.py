"""Parte el texto en pedazos cortos y fija cuánto debe durar cada uno.

TTSLibre predice una sola duración por frase y esa predicción tiende al
promedio de sus datos de entrenamiento (clips de unos 5 s): a las frases
cortas les da tiempo de más y a las largas, de menos. Supertonic, la
arquitectura de la que sale, parte el texto en oraciones y une los pedazos
con silencio (`supertone-inc/supertonic`, `py/helper.py`).

Acá se hace lo mismo, con pedazos más cortos, y además se limita la velocidad
de cada pedazo a un rango medido en las tomas que Whisper transcribió sin
errores (unos 8 caracteres por segundo).
"""

import re

# f14 (87 caracteres) salió bien entera; f20 (176) no.
MAX_CHARS = 90
# Rango de velocidad en caracteres por segundo (letras, cifras y espacios).
# Las tomas sin errores de ttslibre_20261202T172419Z van de 7,1 a 9,9.
MIN_RATE = 7.0
MAX_RATE = 10.0
PAUSE_SENTENCE = 0.3   # entre oraciones, como Supertonic
PAUSE_COMMA = 0.15     # donde había coma, punto y coma o dos puntos
PAUSE_WORD = 0.05      # corte forzado entre palabras

CONJUNCTIONS = ("y", "e", "o", "pero", "porque", "como", "que", "aunque", "cuando", "mientras")
# No cortar «cuarenta | y cinco».
TENS = ("treinta", "cuarenta", "cincuenta", "sesenta", "setenta", "ochenta", "noventa")


def spoken_chars(text):
    """Caracteres que se pronuncian: letras, cifras y espacios, sin puntuación."""
    return len(re.sub(r"[^\w ]", "", text).strip())


def _split_words(text, max_chars, pause):
    """Corta antes de una conjunción cercana al medio; si no hay, en el espacio más cercano."""
    if spoken_chars(text) <= max_chars:
        return [(text, pause)]
    words = text.split()
    middle = len(text) / 2
    candidates = [
        i for i, w in enumerate(words)
        if i > 0 and w.lower() in CONJUNCTIONS and words[i - 1].lower() not in TENS
    ]
    if not candidates:
        candidates = list(range(1, len(words)))
    if not candidates:
        return [(text, pause)]

    def position(i):
        return len(" ".join(words[:i]))

    cut = min(candidates, key=lambda i: abs(position(i) - middle))
    left, right = " ".join(words[:cut]), " ".join(words[cut:])
    return _split_words(left, max_chars, PAUSE_WORD) + _split_words(right, max_chars, pause)


def split_text(text, max_chars=MAX_CHARS):
    """Devuelve [(pedazo, segundos de silencio después)]. El último lleva silencio 0."""
    pieces = []
    sentences = [s for s in re.split(r"(?<=[.!?…])\s+", text.strip()) if s]
    for sentence in sentences:
        if spoken_chars(sentence) <= max_chars:
            pieces.append((sentence, PAUSE_SENTENCE))
            continue
        # Partes separadas por coma, punto y coma o dos puntos (la puntuación queda a la izquierda).
        parts = [p for p in re.split(r"(?<=[,;:])\s+", sentence) if p]
        merged = []
        for part in parts:
            if merged and spoken_chars(merged[-1] + " " + part) <= max_chars:
                merged[-1] = merged[-1] + " " + part
            else:
                merged.append(part)
        for i, part in enumerate(merged):
            pause = PAUSE_SENTENCE if i == len(merged) - 1 else PAUSE_COMMA
            pieces.extend(_split_words(part, max_chars, pause))
    if pieces:
        pieces[-1] = (pieces[-1][0], 0.0)
    return pieces


def target_seconds(text, predicted_seconds, min_rate=MIN_RATE, max_rate=MAX_RATE):
    """Mantiene la duración predicha si cae en el rango de velocidad; si no, la lleva al borde."""
    chars = max(spoken_chars(text), 1)
    return min(max(predicted_seconds, chars / max_rate), chars / min_rate)
