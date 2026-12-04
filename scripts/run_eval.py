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
    "motor", "voz", "variante", "frase_id", "tipo", "texto", "toma", "seed", "archivo",
    "estado", "error", "segundos_sintesis", "segundos_audio", "rtf", "sha256",
    "texto_normalizado", "fonemas", "simbolos_desconocidos",
]
# Se completan a mano al escuchar.
REVIEW_FIELDS = [
    "repeticiones", "omisiones", "inserciones", "pronunciacion", "acento", "artefactos", "notas",
]


def wav_seconds(path: Path) -> float:
    with wave.open(str(path), "rb") as handle:
        return handle.getnframes() / handle.getframerate()


def run(engine_name, jobs, phrases, takes, base_seed, out_dir, make_synth):
    """jobs es una lista de pares (voz, variante); la variante puede ser "".

    make_synth(seed, voz, variante) devuelve synth(texto, ruta_wav), que puede
    devolver un dict con columnas extra, como los fonemas usados.
    """
    audio_dir = out_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    several = len(jobs) > 1

    for take in range(1, takes + 1):
        seed = base_seed + take - 1
        for voice, variant in jobs:
            synth = make_synth(seed, voice, variant)
            prefix = "_".join(filter(None, [engine_name, voice if several else "", variant]))
            for phrase in phrases:
                name = f"{prefix}_{phrase['id']}_t{take}.wav"
                path = audio_dir / name
                row = dict.fromkeys(METRIC_FIELDS + REVIEW_FIELDS, "")
                row.update(
                    motor=engine_name, voz=voice, variante=variant, frase_id=phrase["id"],
                    tipo=phrase["tipo"], texto=phrase["texto"], toma=take, seed=seed,
                    archivo=f"audio/{name}",
                )
                try:
                    start = time.perf_counter()
                    extra = synth(phrase["texto"], path)
                    elapsed = time.perf_counter() - start
                    row.update(extra or {})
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
                warning = row["simbolos_desconocidos"]
                print(
                    f"[{row['estado']}] toma {take} {voice} {variant} {phrase['id']} {row['error']}"
                    + (f" AVISO, símbolos descartados: {warning}" if warning else "")
                )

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

    if engine.get("model_path"):
        model = Path(engine["model_path"])
    else:
        model_name = next(f["path"] for f in engine["files"] if f["path"].endswith(".onnx"))
        model = models_dir / "piper" / Path(model_name).name
    syn_config = SynthesisConfig(**engine["synthesis"])

    def make_synth(seed, _voice, _variant):
        # La semilla debe fijarse antes de crear la sesión de ONNX Runtime.
        onnxruntime.set_seed(seed)
        voice = PiperVoice.load(model)

        def synth(text, path):
            with wave.open(str(path), "wb") as wav_file:
                voice.synthesize_wav(text, wav_file, syn_config=syn_config)

        return synth

    return make_synth


def kokoro_factory(engine, models_dir):
    import numpy
    import torch
    from kokoro import KModel, KPipeline

    from numeros import normalize_numbers
    from rioplatense import adapt, unknown_symbols

    base = models_dir / "kokoro"
    # Con rutas locales, el modelo y las voces salen de los archivos ya verificados.
    model = KModel(
        repo_id=engine["source_repo"],
        config=str(base / "config.json"),
        model=str(base / "kokoro-v1_0.pth"),
    ).eval()
    pipeline = KPipeline(lang_code=engine["lang_code"], repo_id=engine["source_repo"], model=False)
    speed = engine["synthesis"]["speed"]

    def make_synth(seed, voice, variant):
        torch.manual_seed(seed)
        pack = torch.load(base / f"{voice}.pt", weights_only=True)

        def synth(text, path):
            spoken = normalize_numbers(text) if variant == "rioplatense" else text
            phonemes, _ = pipeline.g2p(spoken)
            if variant == "rioplatense":
                phonemes = adapt(phonemes)
            if not 0 < len(phonemes) <= 510:
                raise ValueError(f"cadena de fonemas de largo {len(phonemes)}; el rango es 1 a 510")
            audio = model(phonemes, pack[len(phonemes) - 1], speed)
            pcm = (numpy.clip(audio.numpy(), -1.0, 1.0) * 32767).astype("<i2")
            with wave.open(str(path), "wb") as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(engine["sample_rate"])
                wav_file.writeframes(pcm.tobytes())
            return {
                "texto_normalizado": spoken,
                "fonemas": phonemes,
                "simbolos_desconocidos": unknown_symbols(phonemes, model.vocab),
            }

        return synth

    return make_synth


def ttslibre_factory(engine, models_dir):
    import numpy
    import torch
    import vocos

    from numeros import normalize_numbers
    from partir import split_text, target_seconds

    # El código de TTSLibre llama a torch.load sin weights_only; desde torch 2.6
    # el valor por defecto es el cargador seguro.
    if tuple(int(x) for x in torch.__version__.split("+")[0].split(".")[:2]) < (2, 6):
        raise RuntimeError(f"TTSLibre necesita torch 2.6 o posterior; hay {torch.__version__}")

    base = models_dir / "ttslibre"
    # Comprobación previa: todos los archivos de pesos se pueden abrir con el cargador seguro.
    for path in [*base.glob("*.pt"), base / "pytorch_model.bin"]:
        torch.load(path, map_location="cpu", weights_only=True)

    def load_vocos(cls, repo_id=None, revision=None):
        # Usa los archivos verificados en vez de bajarlos de Hugging Face sin revisión fija.
        model = cls.from_hparams(str(base / "config.yaml"))
        model.load_state_dict(
            torch.load(base / "pytorch_model.bin", map_location="cpu", weights_only=True)
        )
        return model.eval()

    vocos.Vocos.from_pretrained = classmethod(load_vocos)

    sys.path.insert(0, str(base / "code" / engine["code"]["experiment"]))
    from common import load_config
    from synth import Synth

    config = load_config()
    config["data"]["prep_dir"] = str(base)  # ahí está latent_stats.pt
    model = Synth(config, run=str(base / "ttl.pt"), ae_run=str(base / "ae.pt"), device="cpu")
    params = engine["synthesis"]

    rate = engine["sample_rate"]

    @torch.no_grad()
    def predicted_seconds(text, zref, rmask):
        # Mismo cálculo que synth.py antes de aplicar duration_scale.
        ids = torch.tensor([model.tok.encode(model.tag(text, None))], device=model.dev)
        tmask = torch.ones_like(ids, dtype=torch.bool)
        style = zref if isinstance(zref, dict) else model.style_tensors(zref, rmask)
        return model.model.dp(ids, tmask, style=style["dp"]).exp().item() / model.fps

    def split_synth(spoken, zref, rmask):
        """Variante «partido»: pedazos cortos, velocidad acotada y silencio entre pedazos."""
        out, plan = [], []
        for piece, pause in split_text(spoken):
            predicted = predicted_seconds(piece, zref, rmask)
            target = target_seconds(piece, predicted)
            scale = target / predicted * params["duration_scale"]
            wav, _ = model(piece, zref, rmask, steps=params["steps"], cfg=params["cfg"], duration_scale=scale)
            out += [wav, numpy.zeros(int(pause * rate), dtype=wav.dtype)]
            plan.append(f"{piece} [{predicted:.1f}>{target:.1f}s]")
        return numpy.concatenate(out), " | ".join(plan)

    def make_synth(seed, voice, variant):
        zref, rmask = model.style(str(base / f"{voice}.pt"))
        torch.manual_seed(seed)

        def synth(text, path):
            # El modelo lee caracteres: las cifras no están en su vocabulario.
            spoken = normalize_numbers(text)
            unknown = "".join(dict.fromkeys(ch for ch in spoken if ch not in model.tok.idx))
            if variant == "partido":
                wav, spoken = split_synth(spoken, zref, rmask)
            else:
                wav, _ = model(spoken, zref, rmask, **params)
            pcm = (numpy.clip(wav, -1.0, 1.0) * 32767).astype("<i2")
            with wave.open(str(path), "wb") as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(rate)
                wav_file.writeframes(pcm.tobytes())
            return {"texto_normalizado": spoken, "simbolos_desconocidos": unknown}

        return synth

    return make_synth


ENGINES = {
    "piper": (piper_factory, ["piper-tts", "onnxruntime", "numpy"]),
    "kokoro": (kokoro_factory, [
        "kokoro", "misaki", "torch", "transformers", "numpy",
        "phonemizer-fork", "espeakng-loader",
    ]),
    "ttslibre": (ttslibre_factory, [
        "torch", "torchaudio", "vocos", "encodec", "soundfile", "numpy",
    ]),
}


def build_jobs(engine):
    voices = engine.get("voices") or [engine["voice_id"]]
    return [(voice, variant) for voice in voices for variant in engine.get("variants") or [""]]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", required=True, choices=sorted(ENGINES))
    parser.add_argument("--takes", type=int, default=3)
    parser.add_argument("--voice", help="usar solo esta voz")
    parser.add_argument("--variant", help="usar solo esta variante")
    parser.add_argument("--seed", type=int, default=1000)
    parser.add_argument("--limit", type=int, help="usar solo las primeras N frases")
    parser.add_argument("--models-dir", type=Path, default=ROOT / "models")
    parser.add_argument("--out", type=Path, default=ROOT / "outputs")
    parser.add_argument("--onnx", type=Path, help="solo piper: usar este modelo entrenado (con su .onnx.json al lado)")
    args = parser.parse_args()
    if args.onnx and args.engine != "piper":
        parser.error("--onnx es solo para --engine piper")

    config = json.loads((ROOT / "config" / "engines.json").read_text(encoding="utf-8"))
    phrases = json.loads((ROOT / "data" / "frases.es-AR.json").read_text(encoding="utf-8"))
    engine = config[args.engine]
    if args.onnx:
        engine = dict(engine, voice_id=args.onnx.stem, model_path=str(args.onnx.resolve()), files=[])
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = args.out / f"{args.engine}_{stamp}"

    factory, packages = ENGINES[args.engine]
    jobs = build_jobs(engine)
    if args.voice:
        jobs = [job for job in jobs if job[0] == args.voice]
        if not jobs:
            parser.error(f"voz desconocida para {args.engine}: {args.voice}")
    if args.variant:
        jobs = [job for job in jobs if job[1] == args.variant]
        if not jobs:
            parser.error(f"variante desconocida para {args.engine}: {args.variant}")
    rows = run(
        args.engine, jobs, phrases[: args.limit], args.takes, args.seed,
        out_dir, factory(engine, args.models_dir),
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
        "paquetes": package_versions(packages),
        "combinaciones": jobs,
        "con_simbolos_desconocidos": sum(bool(row["simbolos_desconocidos"]) for row in rows),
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
