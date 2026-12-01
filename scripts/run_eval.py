"""Genera todas las frases en varias tomas y guarda audios, métricas y planilla de escucha.

No elige tomas: se conservan todas, incluidas las que fallan.
"""

import argparse
import csv
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
import wave
import zipfile
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

METRIC_FIELDS = [
    "motor", "voz", "frase_id", "tipo", "texto", "toma", "seed", "archivo",
    "estado", "error", "segundos_sintesis", "segundos_audio", "rtf", "sha256",
]
# Se completan a mano al escuchar.
REVIEW_FIELDS = [
    "repeticiones", "omisiones", "inserciones", "pronunciacion", "acento", "artefactos", "notas",
]


def wav_seconds(path: Path) -> float:
    with wave.open(str(path), "rb") as handle:
        return handle.getnframes() / handle.getframerate()


def run(engine_name, voice_id, phrases, takes, base_seed, out_dir, make_synth):
    """make_synth(seed) devuelve una función synth(texto, ruta_wav)."""
    audio_dir = out_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    rows = []

    for take in range(1, takes + 1):
        seed = base_seed + take - 1
        synth = make_synth(seed)
        for phrase in phrases:
            name = f"{engine_name}_{phrase['id']}_t{take}.wav"
            path = audio_dir / name
            row = dict.fromkeys(METRIC_FIELDS + REVIEW_FIELDS, "")
            row.update(
                motor=engine_name, voz=voice_id, frase_id=phrase["id"], tipo=phrase["tipo"],
                texto=phrase["texto"], toma=take, seed=seed, archivo=f"audio/{name}",
            )
            try:
                start = time.perf_counter()
                synth(phrase["texto"], path)
                elapsed = time.perf_counter() - start
                duration = wav_seconds(path)
                if duration <= 0:
                    raise ValueError("el audio está vacío")
                row.update(
                    estado="ok",
                    segundos_sintesis=round(elapsed, 4),
                    segundos_audio=round(duration, 4),
                    rtf=round(elapsed / duration, 4),
                    sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                )
            except Exception as error:  # un fallo se registra y la corrida sigue
                row.update(estado="fallo", error=f"{type(error).__name__}: {error}")
            rows.append(row)
            print(f"[{row['estado']}] toma {take} {phrase['id']} {row['error']}")

    with (out_dir / "resultados.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=METRIC_FIELDS + REVIEW_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    return rows


def peak_memory_mb():
    """Pico de memoria del proceso completo. En Windows no se mide y devuelve None."""
    try:
        import resource
    except ImportError:
        return None
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return round(peak / (1024 * 1024 if sys.platform == "darwin" else 1024), 1)


def git_commit():
    try:
        return subprocess.check_output(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def package_versions(names):
    versions = {}
    for name in names:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = None
    return versions


def piper_factory(engine, models_dir):
    import onnxruntime
    from piper import PiperVoice
    from piper.config import SynthesisConfig

    model_name = next(f["path"] for f in engine["files"] if f["path"].endswith(".onnx"))
    model = models_dir / "piper" / Path(model_name).name
    syn_config = SynthesisConfig(**engine["synthesis"])

    def make_synth(seed):
        # La semilla debe fijarse antes de crear la sesión de ONNX Runtime.
        onnxruntime.set_seed(seed)
        voice = PiperVoice.load(model)

        def synth(text, path):
            with wave.open(str(path), "wb") as wav_file:
                voice.synthesize_wav(text, wav_file, syn_config=syn_config)

        return synth

    return make_synth


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", required=True, choices=["piper"])
    parser.add_argument("--takes", type=int, default=3)
    parser.add_argument("--seed", type=int, default=1000)
    parser.add_argument("--limit", type=int, help="usar solo las primeras N frases")
    parser.add_argument("--models-dir", type=Path, default=ROOT / "models")
    parser.add_argument("--out", type=Path, default=ROOT / "outputs")
    args = parser.parse_args()

    config = json.loads((ROOT / "config" / "engines.json").read_text(encoding="utf-8"))
    phrases = json.loads((ROOT / "data" / "frases.es-AR.json").read_text(encoding="utf-8"))
    engine = config[args.engine]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = args.out / f"{args.engine}_{stamp}"

    rows = run(
        args.engine, engine["voice_id"], phrases[: args.limit], args.takes, args.seed,
        out_dir, piper_factory(engine, args.models_dir),
    )

    failures = sum(row["estado"] != "ok" for row in rows)
    environment = {
        "fecha_utc": stamp,
        "commit": git_commit(),
        "kaggle": "KAGGLE_KERNEL_RUN_TYPE" in os.environ,
        "dispositivo": "cpu",
        "plataforma": platform.platform(),
        "cpu": platform.processor() or platform.machine(),
        "nucleos": os.cpu_count(),
        "python": platform.python_version(),
        "paquetes": package_versions(["piper-tts", "onnxruntime", "numpy"]),
        "memoria_pico_mb": peak_memory_mb(),
        "motor": engine,
        "tomas": args.takes,
        "seed_base": args.seed,
        "generaciones": len(rows),
        "fallos": failures,
    }
    (out_dir / "entorno.json").write_text(
        json.dumps(environment, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    archive = out_dir.parent / f"{out_dir.name}.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
        for path in sorted(out_dir.rglob("*")):
            if path.is_file():
                bundle.write(path, path.relative_to(out_dir))

    print(f"\n{len(rows)} generaciones, {failures} fallos\nZIP: {archive}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
