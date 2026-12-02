"""Descarga los archivos de un motor desde su fuente original y verifica su integridad."""

import argparse
import hashlib
import json
import subprocess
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


def file_url(engine: dict, spec: dict) -> str:
    """Un archivo puede venir de otro repositorio de Hugging Face que el del motor."""
    repo = spec.get("repo", engine["source_repo"])
    revision = spec.get("revision", engine["revision"])
    return f"https://huggingface.co/{repo}/resolve/{revision}/{spec['path']}"


def download(engine: dict, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    for spec in engine["files"]:
        target = dest / Path(spec["path"]).name
        if target.exists():
            verify(target, spec)
            print(f"OK (ya estaba): {target.name}")
            continue

        partial = target.with_name(target.name + ".part")
        print(f"Descargando {target.name} ({spec['size'] / 1e6:.1f} MB)")
        urllib.request.urlretrieve(file_url(engine, spec), partial)
        verify(partial, spec)
        partial.replace(target)
        print(f"OK: {target.name}")


def git(*args, cwd):
    # safe.directory solo para este comando: en discos sin dueño (exFAT, FAT32)
    # git rechaza la carpeta. No toca la configuración global.
    safe = f"safe.directory={Path(cwd).resolve().as_posix()}"
    return subprocess.run(
        ["git", "-c", safe, *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


def fetch_code(code: dict, dest: Path) -> None:
    """Trae el código del motor exactamente en el commit fijado."""
    if not (dest / ".git").exists():
        dest.mkdir(parents=True, exist_ok=True)
        git("init", "-q", cwd=dest)
        git("remote", "add", "origin", code["repo"], cwd=dest)
        print(f"Descargando código {code['repo']} @ {code['commit'][:7]}")
        git("fetch", "-q", "--depth", "1", "origin", code["commit"], cwd=dest)
        git("checkout", "-q", "--detach", "FETCH_HEAD", cwd=dest)
    head = git("rev-parse", "HEAD", cwd=dest)
    if head != code["commit"]:
        raise ValueError(f"código en {head}, se esperaba {code['commit']}")
    print(f"OK: código en {head[:7]}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", required=True, choices=["kokoro", "piper", "ttslibre"])
    parser.add_argument("--models-dir", type=Path, default=ROOT / "models")
    args = parser.parse_args()

    config = json.loads((ROOT / "config" / "engines.json").read_text(encoding="utf-8"))
    engine = config[args.engine]
    dest = args.models_dir / args.engine
    download(engine, dest)
    if "code" in engine:
        fetch_code(engine["code"], dest / "code")


if __name__ == "__main__":
    main()
