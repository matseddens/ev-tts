"""Corre `python -m piper_tts.train` sin el checkpoint que se guía por `val_mos`.

`entrenar_voz.py` desactiva UTMOS (`--model.mos_metric none`) porque se baja con
torch.hub y ejecuta código de un repo de terceros. Sin esa métrica, el
checkpoint por `val_mos` que Piper agrega por defecto corta el entrenamiento en
la primera validación (Lightning no encuentra la clave). Este script quita solo
ese callback y deja el resto igual: los mejores por `val_mel` y `last.ckpt`.

Recibe los mismos argumentos que `python -m piper_tts.train`.
"""

from piper_tts.train import __main__ as piper_cli

_piper_callbacks = piper_cli._default_callbacks


def callbacks_without_mos():
    return [cb for cb in _piper_callbacks() if getattr(cb, "monitor", None) != "val_mos"]


if __name__ == "__main__":
    piper_cli._default_callbacks = callbacks_without_mos
    piper_cli.main()
