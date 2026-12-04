"""Ajusta una voz de Piper con el dataset que arma `preparar_voz.py` y la exporta a ONNX.

Uso (con el Python del entorno donde está instalado `piper1-gpl[train]`):
    python scripts/entrenar_voz.py --datos /kaggle/temp/voz --trabajo /kaggle/temp/entreno --salida /kaggle/working

Todo lo fijo está en `config/voz.json`: checkpoint base con su hash, versión del
entrenador y parámetros. `--epocas` cambia solo la cantidad de épocas, para una
prueba corta. Si en `--trabajo` ya hay un `last.ckpt`, sigue desde ahí en lugar
de empezar de nuevo.

No usa la métrica UTMOS del entrenador (`--model.mos_metric none`): se baja con
torch.hub y ejecuta código de un repo de terceros. Los checkpoints se eligen por
`val_mel` y por el último (ver `piper_fit.py`); la calidad se juzga escuchando
y con Whisper.
"""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def base_checkpoint(base, folder):
    """Baja el checkpoint base (si falta) y comprueba tamaño y sha256."""
    target = folder / Path(base["archivo"]).name.replace("=", "_")
    if not target.exists():
        url = f"https://huggingface.co/datasets/{base['repo']}/resolve/{base['revision']}/{base['archivo']}"
        partial = target.with_suffix(".part")
        print(f"Bajando {url}", flush=True)
        with urllib.request.urlopen(url, timeout=120) as response, open(partial, "wb") as handle:
            shutil.copyfileobj(response, handle, 1 << 20)
        partial.rename(target)
    if target.stat().st_size != base["tamano"] or sha256(target) != base["sha256"]:
        target.unlink()
        sys.exit(f"El checkpoint base no coincide con config/voz.json: {target.name}")
    return target


def last_checkpoint(work):
    found = sorted(work.rglob("last.ckpt"), key=lambda p: p.stat().st_mtime)
    return found[-1] if found else None


def last_progress(text):
    """Última línea de progreso de Lightning (la barra se reescribe con \\r)."""
    lines = [part.strip() for part in text.replace("\r", "\n").split("\n") if part.strip()]
    for line in reversed(lines):
        if line.startswith("Epoch"):
            return line
    return lines[-1] if lines else ""


def run_logged(command, log_path, every=120):
    """Corre el entrenamiento con la salida a un archivo y muestra una línea cada `every` segundos.

    La barra de progreso de Lightning en el notebook son miles de líneas, y la
    página de Kaggle se congela.
    """
    start = time.monotonic()
    with open(log_path, "ab") as log:
        process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
        while process.poll() is None:
            time.sleep(every)
            minutes = (time.monotonic() - start) / 60
            print(f"[{minutes:5.0f} min] {last_progress(tail(log_path, 20000))[:200]}", flush=True)
    if process.returncode:
        print(tail(log_path, 4000))
        sys.exit(f"El entrenamiento terminó con código {process.returncode}. Log: {log_path}")


def tail(path, size):
    with open(path, "rb") as handle:
        handle.seek(max(0, path.stat().st_size - size))
        return handle.read().decode("utf-8", "replace")


def train_command(voice, data, work, base_ckpt, epochs, resume=None):
    params = voice["entrenamiento"]
    command = [
        sys.executable, str(ROOT / "scripts" / "piper_fit.py"), "fit",
        "--data.voice_name", voice["nombre"],
        "--data.csv_path", str(data / "metadata.csv"),
        "--data.audio_dir", str(data / "audio"),
        "--data.espeak_voice", params["espeak_voice"],
        "--data.cache_dir", str(work / "cache"),
        "--data.config_path", str(work / "config.json"),
        "--data.batch_size", str(params["batch_size"]),
        "--model.sample_rate", str(params["sample_rate"]),
        "--model.mos_metric", "none",
        "--trainer.max_epochs", str(epochs),
        # Lightning guarda last.ckpt solo al validar cuando no valida en cada época,
        # así que con menos épocas que el intervalo tiene que validar al final.
        "--trainer.check_val_every_n_epoch", str(min(params["check_val_every_n_epoch"], epochs)),
        "--trainer.default_root_dir", str(work),
        "--trainer.accelerator", "gpu",
        "--trainer.devices", "1",
        "--seed_everything", str(params["seed"]),
    ]
    if resume:
        command += ["--ckpt_path", str(resume)]
    else:
        command += ["--model.warmstart_ckpt", str(base_ckpt)]
    return command


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--datos", type=Path, required=True, help="carpeta con metadata.csv y audio/")
    parser.add_argument("--trabajo", type=Path, required=True)
    parser.add_argument("--salida", type=Path, required=True)
    parser.add_argument("--epocas", type=int, help="por defecto, las de config/voz.json")
    args = parser.parse_args()

    voice = json.loads((ROOT / "config" / "voz.json").read_text(encoding="utf-8"))
    epochs = args.epocas or voice["entrenamiento"]["max_epochs"]
    args.trabajo.mkdir(parents=True, exist_ok=True)
    args.salida.mkdir(parents=True, exist_ok=True)

    resume = last_checkpoint(args.trabajo)
    base_ckpt = None if resume else base_checkpoint(voice["base"], args.trabajo)
    command = train_command(voice, args.datos, args.trabajo, base_ckpt, epochs, resume)
    print(("Sigue desde " + str(resume)) if resume else "Empieza desde la base", flush=True)
    print(" ".join(command), flush=True)
    run_logged(command, args.trabajo / "entreno.log")

    final = last_checkpoint(args.trabajo)
    if final is None:
        sys.exit(f"El entrenamiento no dejó ningún last.ckpt en {args.trabajo}")
    onnx = args.salida / f"{voice['nombre']}.onnx"
    subprocess.run(
        [sys.executable, "-m", "piper_tts.train.export_onnx", "--checkpoint", str(final), "--output-file", str(onnx)],
        check=True,
    )
    shutil.copyfile(args.trabajo / "config.json", onnx.with_name(onnx.name + ".json"))
    shutil.copyfile(final, args.salida / f"{voice['nombre']}.ckpt")
    shutil.copyfile(args.trabajo / "entreno.log", args.salida / "entreno.log")
    print(f"Modelo: {onnx}\nCheckpoint: {final}")


if __name__ == "__main__":
    main()
