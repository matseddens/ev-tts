"""Pruebas sin red ni modelos: usan un sintetizador falso."""

import csv
import hashlib
import json
import sys
import tempfile
import unittest
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from download_models import verify  # noqa: E402
from run_eval import run  # noqa: E402


def load(*parts):
    return json.loads(ROOT.joinpath(*parts).read_text(encoding="utf-8"))


def fake_factory(seed):
    def synth(text, path):
        if text == "rompe":
            raise RuntimeError("fallo simulado")
        with wave.open(str(path), "wb") as handle:
            handle.setnchannels(1)
            handle.setsampwidth(2)
            handle.setframerate(1000)
            handle.writeframes(b"\x00\x00" * 500)

    return synth


class ConfigTests(unittest.TestCase):
    def test_twenty_phrases_with_unique_ids(self):
        phrases = load("data", "frases.es-AR.json")
        self.assertEqual(len(phrases), 20)
        self.assertEqual(len({p["id"] for p in phrases}), 20)

    def test_piper_pins_are_complete(self):
        piper = load("config", "engines.json")["piper"]
        self.assertEqual(len(piper["revision"]), 40)
        for spec in piper["files"]:
            if "sha256" in spec:
                self.assertEqual(len(spec["sha256"]), 64)
            else:
                self.assertEqual(len(spec["git_blob_sha1"]), 40)
        requirement = (ROOT / "requirements" / "piper.txt").read_text().strip()
        self.assertEqual(requirement, piper["package"])

    def test_notebook_is_valid_and_has_no_outputs(self):
        notebook = load("notebooks", "ev-tts-kaggle.ipynb")
        for cell in notebook["cells"]:
            if cell["cell_type"] == "code":
                self.assertEqual(cell["outputs"], [])


class VerifyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "x.bin"
        self.path.write_bytes(b"hola")

    def tearDown(self):
        self.tmp.cleanup()

    def test_accepts_matching_hashes(self):
        verify(self.path, {"size": 4, "sha256": hashlib.sha256(b"hola").hexdigest()})
        verify(self.path, {"size": 4, "git_blob_sha1": hashlib.sha1(b"blob 4\0hola").hexdigest()})

    def test_rejects_bad_size_bad_hash_and_missing_hash(self):
        for spec in ({"size": 5, "sha256": "0" * 64}, {"size": 4, "sha256": "0" * 64}, {"size": 4}):
            with self.assertRaises(ValueError):
                verify(self.path, spec)


class RunTests(unittest.TestCase):
    def test_keeps_every_take_and_records_failures(self):
        phrases = [
            {"id": "a", "tipo": "t", "texto": "hola"},
            {"id": "b", "tipo": "t", "texto": "rompe"},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            rows = run("fake", "voz", phrases, 3, 10, out, fake_factory)
            with (out / "resultados.csv").open(encoding="utf-8-sig", newline="") as handle:
                saved = list(csv.DictReader(handle))

        self.assertEqual(len(rows), 6)
        self.assertEqual(len(saved), 6)
        self.assertEqual([r["estado"] for r in rows].count("fallo"), 3)
        self.assertEqual({r["seed"] for r in rows}, {10, 11, 12})
        self.assertEqual(rows[0]["segundos_audio"], 0.5)
        self.assertIn("repeticiones", saved[0])


if __name__ == "__main__":
    unittest.main()
