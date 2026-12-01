"""Adapta fonemas IPA de español (espeak-ng `es`) a un perfil bonaerense.

Es una primera aproximación experimental, no una gramática completa:
- yeísmo rehilado: las realizaciones de «ll» y de «y» consonántica pasan a [ʃ];
- seseo: [θ] pasa a [s].

No toca [j] (como en «hielo») ni [ʧ] (como en «che»). No aspira la /s/.
Qué símbolos emite espeak-ng para cada palabra se comprueba en la columna
`fonemas` de resultados.csv.
"""

# El orden importa: las secuencias largas van primero.
RULES = (
    ("ɟʝ", "ʃ"),
    ("ʎ", "ʃ"),
    ("ʝ", "ʃ"),
    ("ɟ", "ʃ"),
    ("θ", "s"),
)


def adapt(phonemes: str) -> str:
    for old, new in RULES:
        phonemes = phonemes.replace(old, new)
    return phonemes


def unknown_symbols(phonemes: str, vocab) -> str:
    """Símbolos que el modelo descartaría sin avisar, sin repetir y en orden de aparición."""
    return "".join(dict.fromkeys(s for s in phonemes if s not in vocab))
