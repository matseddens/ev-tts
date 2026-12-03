"""Transcribe las tomas de una corrida con Whisper y las compara con el texto esperado.

Uso:
    python scripts/transcribir.py RUTA_DE_LA_CORRIDA [--model large-v3] [--device cuda]

Escribe `transcripciones.csv` en la carpeta de la corrida, con WER, CER y las
palabras omitidas, agregadas o cambiadas en cada toma. Si existe el ZIP de la
corrida, también lo agrega ahí. Al final imprime un resumen por voz y variante.

Whisper tiende a corregir lo que oye: una toma con WER 0 puede igual tener
errores de pronunciación. Sirve para encontrar omisiones, repeticiones,
palabras trabadas y alucinaciones, no para aprobar una toma sin escucharla.
"""

import argparse
import csv
import os
import re
import sys
import unicodedata
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from numeros import normalize_numbers  # noqa: E402

FIELDS = [
    "voz", "variante", "frase_id", "toma", "archivo", "referencia", "transcripcion",
    "wer", "cer", "omitidas", "agregadas", "cambiadas",
]


def normalize(text):
    """Minúsculas, cifras en palabras, sin tildes (salvo ñ) ni puntuación."""
    text = normalize_numbers(text).lower().replace("ñ", "\0")
    text = "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")
    text = text.replace("\0", "ñ")
    return re.sub(r"[^\wñ]+", " ", text).split()


def align(ref, hyp):
    """Distancia de edición con la lista de operaciones (Levenshtein)."""
    rows, cols = len(ref) + 1, len(hyp) + 1
    dist = [[0] * cols for _ in range(rows)]
    for i in range(rows):
        dist[i][0] = i
    for j in range(cols):
        dist[0][j] = j
    for i in range(1, rows):
        for j in range(1, cols):
            cost = 0 if ref[i - 1] == hyp[j - 1] else 1
            dist[i][j] = min(dist[i - 1][j] + 1, dist[i][j - 1] + 1, dist[i - 1][j - 1] + cost)
    ops, i, j = [], len(ref), len(hyp)
    while i or j:
        # Ante un empate se prefiere omisión o inserción a cambio: una palabra
        # repetida o salteada se lee mejor así.
        if i and j and ref[i - 1] == hyp[j - 1] and dist[i][j] == dist[i - 1][j - 1]:
            i, j = i - 1, j - 1
        elif j and dist[i][j] == dist[i][j - 1] + 1:
            ops.append(("insercion", hyp[j - 1]))
            j -= 1
        elif i and dist[i][j] == dist[i - 1][j] + 1:
            ops.append(("omision", ref[i - 1]))
            i -= 1
        else:
            ops.append(("cambio", f"{ref[i - 1]}>{hyp[j - 1]}"))
            i, j = i - 1, j - 1
    return dist[-1][-1], ops[::-1]


def compare(reference, hypothesis):
    ref, hyp = normalize(reference), normalize(hypothesis)
    errors, ops = align(ref, hyp)
    char_errors, _ = align(list(" ".join(ref)), list(" ".join(hyp)))
    pick = lambda kind: " ".join(word for op, word in ops if op == kind)  # noqa: E731
    return {
        "wer": round(errors / max(len(ref), 1), 3),
        "cer": round(char_errors / max(len(" ".join(ref)), 1), 3),
        "omitidas": pick("omision"),
        "agregadas": pick("insercion"),
        "cambiadas": pick("cambio"),
    }


def summarize(rows):
    """WER medio por voz y variante, y por frase."""
    groups = {}
    for row in rows:
        groups.setdefault((row["voz"], row["variante"]), []).append(row["wer"])
    lines = ["voz / variante: WER medio | tomas sin diferencias | tomas con WER >= 0,3"]
    for (voice, variant), wers in sorted(groups.items()):
        lines.append(
            f"  {voice} {variant or '-'}: {sum(wers) / len(wers):.3f} | "
            f"{sum(w == 0 for w in wers)}/{len(wers)} | {sum(w >= 0.3 for w in wers)}/{len(wers)}"
        )
    variants = sorted({row["variante"] for row in rows})
    lines.append("\nWER medio por frase (" + " / ".join(v or "-" for v in variants) + ")")
    for phrase in sorted({row["frase_id"] for row in rows}):
        values = []
        for variant in variants:
            wers = [r["wer"] for r in rows if r["frase_id"] == phrase and r["variante"] == variant]
            values.append(f"{sum(wers) / len(wers):.2f}" if wers else "-")
        lines.append(f"  {phrase}: " + " / ".join(values))
    return "\n".join(lines)


def nvidia_lib_dirs():
    """Carpetas de cuBLAS y cuDNN de los paquetes nvidia-* de pip (bin en Windows, lib en Linux)."""
    import importlib.util

    sub = "bin" if os.name == "nt" else "lib"
    dirs = []
    for package in ("nvidia.cublas", "nvidia.cudnn"):
        spec = importlib.util.find_spec(package)
        if spec and spec.submodule_search_locations:
            lib_dir = Path(list(spec.submodule_search_locations)[0]) / sub
            if lib_dir.is_dir():
                dirs.append(str(lib_dir))
    return dirs


def enable_cuda_libs():
    """Hace visibles cuBLAS y cuDNN para ctranslate2.

    En Windows alcanza con agregar las carpetas. En Linux el cargador lee
    LD_LIBRARY_PATH solo al arrancar el proceso, así que el script se vuelve
    a lanzar a sí mismo con la variable puesta (una sola vez).
    """
    dirs = nvidia_lib_dirs()
    if not dirs:
        return
    if os.name == "nt":
        for lib_dir in dirs:
            os.add_dll_directory(lib_dir)
            os.environ["PATH"] = lib_dir + os.pathsep + os.environ["PATH"]
        return
    current = os.environ.get("LD_LIBRARY_PATH", "")
    missing = [d for d in dirs if d not in current.split(":")]
    if missing and not os.environ.get("EVTTS_CUDA_REEXEC"):
        env = dict(os.environ, EVTTS_CUDA_REEXEC="1")
        env["LD_LIBRARY_PATH"] = ":".join(missing + ([current] if current else []))
        sys.stdout.flush()
        os.execve(sys.executable, [sys.executable, *sys.argv], env)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--model", default="large-v3")
    parser.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"])
    args = parser.parse_args()

    if args.device != "cpu":
        enable_cuda_libs()
    from faster_whisper import WhisperModel

    device = args.device
    if device == "auto":
        import ctranslate2

        device = "cuda" if ctranslate2.get_cuda_device_count() else "cpu"
    model = WhisperModel(args.model, device=device, compute_type="float16" if device == "cuda" else "int8")

    with (args.run_dir / "resultados.csv").open(encoding="utf-8-sig", newline="") as handle:
        rows = [r for r in csv.DictReader(handle) if r["estado"] == "ok"]

    out = []
    for row in rows:
        segments, _ = model.transcribe(
            str(args.run_dir / row["archivo"]), language="es", beam_size=5,
            temperature=0.0, condition_on_previous_text=False, vad_filter=False,
        )
        hypothesis = " ".join(s.text.strip() for s in segments).strip()
        result = {k: row.get(k, "") for k in ("voz", "variante", "frase_id", "toma", "archivo")}
        result.update(referencia=row["texto"], transcripcion=hypothesis, **compare(row["texto"], hypothesis))
        out.append(result)
        print(f"[{result['wer']:.2f}] {row['voz']} {row['frase_id']} t{row['toma']}: {hypothesis}", flush=True)

    target = args.run_dir / "transcripciones.csv"
    with target.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(out)
    archive = args.run_dir.parent / f"{args.run_dir.name}.zip"
    if archive.exists():
        with zipfile.ZipFile(archive, "a", zipfile.ZIP_DEFLATED) as bundle:
            if target.name not in bundle.namelist():
                bundle.write(target, target.name)
    print(f"\n{len(out)} tomas transcritas con {args.model} en {device}. Archivo: {target}")
    print(summarize(out))


if __name__ == "__main__":
    main()
