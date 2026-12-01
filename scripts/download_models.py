"""Descarga los archivos de un motor desde su fuente original y verifica su integridad."""

import argparse
import hashlib
import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def verify(path: Path, spec: dict) -> None:
    """Lanza ValueError si el tamaño o el hash no coinciden con la configuración."""
    size = path.stat().st_size
    if size != spec["size"]:
        raise ValueError(f"{path.name}: tamaño {size}, se esperaba {spec['size']}")

    if "sha256" in spec:
        digest, expected = hashlib.sha256(), spec["sha256"]
    elif "git_blob_sha1" in spec:
        digest, expected = hashlib.sha1(f"blob {size}\0".encode()), spec["git_blob_sha1"]
    else:
        raise ValueError(f"{path.name}: la configuración no declara un hash")

    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)

    if digest.hexdigest() != expected:
        raise ValueError(f"{path.name}: el hash no coincide")


def download(engine: dict, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    for spec in engine["files"]:
        target = dest / Path(spec["path"]).name
        if target.exists():
            verify(target, spec)
            print(f"OK (ya estaba): {target.name}")
            continue

        url = (
            f"https://huggingface.co/{engine['source_repo']}"
            f"/resolve/{engine['revision']}/{spec['path']}"
        )
        partial = target.with_name(target.name + ".part")
        print(f"Descargando {target.name} ({spec['size'] / 1e6:.1f} MB)")
        urllib.request.urlretrieve(url, partial)
        verify(partial, spec)
        partial.replace(target)
        print(f"OK: {target.name}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", required=True, choices=["kokoro", "piper"])
    parser.add_argument("--models-dir", type=Path, default=ROOT / "models")
    args = parser.parse_args()

    config = json.loads((ROOT / "config" / "engines.json").read_text(encoding="utf-8"))
    download(config[args.engine], args.models_dir / args.engine)


if __name__ == "__main__":
    main()
