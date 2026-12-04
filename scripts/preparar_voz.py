"""Arma el dataset de una hablante de OpenSLR 61 para entrenar Piper.

Uso:
    python scripts/preparar_voz.py --hablante arf_03397 --out /kaggle/temp/voz

Baja el índice y el ZIP de audio de la fuente fijada en `config/voz.json`,
extrae solo los audios de esa hablante y escribe `metadata.csv` con el formato
que espera `piper_tts.train` (`archivo.wav|texto`, sin encabezado). El audio
queda como viene (48 kHz): el entrenador lo pasa a 22.050 Hz y recorta los
silencios del principio y del final.

OpenSLR no publica hashes. El script imprime y guarda el sha256 de lo que bajó,
para poder comprobar que una corrida posterior usó los mismos archivos.
"""

import argparse
import hashlib
import json
import re
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def download(url, target):
    if target.exists():
        return target
    partial = target.with_suffix(target.suffix + ".part")
    with urllib.request.urlopen(url, timeout=120) as response, open(partial, "wb") as handle:
        shutil.copyfileobj(response, handle, 1 << 20)
    partial.rename(target)
    return target


def read_index(path, speaker):
    """Filas (id, texto) de la hablante, en el orden del índice."""
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        file_id, text = line.split("\t", 1)
        if file_id.startswith(speaker + "_"):
            rows.append((file_id, " ".join(text.split())))
    return rows


def metadata_lines(rows):
    """Líneas de metadata.csv. El texto no puede llevar «|», que es el separador."""
    lines = []
    for file_id, text in rows:
        if "|" in text:
            raise ValueError(f"{file_id}: el texto tiene «|»")
        lines.append(f"{file_id}.wav|{text}")
    return lines


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--hablante", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--descargas", type=Path, help="carpeta para los archivos bajados (por defecto, OUT/_descargas)")
    args = parser.parse_args()

    source = json.loads((ROOT / "config" / "voz.json").read_text(encoding="utf-8"))["dataset"]
    if not re.fullmatch(r"ar[fm]_\d{5}", args.hablante):
        parser.error("la hablante tiene la forma arf_00000 o arm_00000")
    kind = "female" if args.hablante.startswith("arf") else "male"
    downloads = args.descargas or args.out / "_descargas"
    downloads.mkdir(parents=True, exist_ok=True)

    index = download(source[f"indice_{kind}"], downloads / f"line_index_{kind}.tsv")
    rows = read_index(index, args.hablante)
    if not rows:
        sys.exit(f"{args.hablante} no aparece en {index.name}")
    print(f"{args.hablante}: {len(rows)} frases en el índice", flush=True)

    archive = download(source[f"audio_{kind}"], downloads / f"es_ar_{kind}.zip")
    audio_dir = args.out / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    wanted = {file_id + ".wav" for file_id, _ in rows}
    with zipfile.ZipFile(archive) as bundle:
        for member in bundle.infolist():
            name = Path(member.filename).name
            if name in wanted:
                with bundle.open(member) as src, open(audio_dir / name, "wb") as dst:
                    shutil.copyfileobj(src, dst)
    found = {p.name for p in audio_dir.glob("*.wav")}
    missing = sorted(wanted - found)
    if missing:
        print(f"AVISO: {len(missing)} audios del índice no están en el ZIP: {', '.join(missing[:5])}")
    rows = [(file_id, text) for file_id, text in rows if file_id + ".wav" in found]

    (args.out / "metadata.csv").write_text("\n".join(metadata_lines(rows)) + "\n", encoding="utf-8")
    info = {
        "hablante": args.hablante,
        "frases": len(rows),
        "faltantes": missing,
        "fuente": source,
        "sha256": {index.name: sha256(index), archive.name: sha256(archive)},
    }
    (args.out / "dataset.json").write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(info["sha256"], indent=2))
    print(f"{len(rows)} frases en {args.out / 'metadata.csv'}")


if __name__ == "__main__":
    main()
