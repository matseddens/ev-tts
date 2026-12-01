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
from rioplatense import adapt, unknown_symbols  # noqa: E402
from run_eval import build_jobs, run  # noqa: E402


def load(*parts):
    return json.loads(ROOT.joinpath(*parts).read_text(encoding="utf-8"))


def fake_factory(seed, voice, variant):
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

    def test_pins_are_complete(self):
        config = load("config", "engines.json")
        for name in ("piper", "kokoro"):
            with self.subTest(name):
                engine = config[name]
                self.assertEqual(len(engine["revision"]), 40)
                for spec in engine["files"]:
                    if "sha256" in spec:
                        self.assertEqual(len(spec["sha256"]), 64)
                    else:
                        self.assertEqual(len(spec["git_blob_sha1"]), 40)
                requirements = (ROOT / "requirements" / f"{name}.txt").read_text(encoding="utf-8")
                self.assertIn(engine["package"], requirements.splitlines())

    def test_every_kokoro_voice_is_downloaded(self):
        kokoro = load("config", "engines.json")["kokoro"]
        paths = {spec["path"] for spec in kokoro["files"]}
        for voice in kokoro["voices"]:
            self.assertIn(f"voices/{voice}.pt", paths)

    def test_jobs_per_engine(self):
        config = load("config", "engines.json")
        self.assertEqual(build_jobs(config["piper"]), [("es_AR-daniela-high", "")])
        self.assertEqual(len(build_jobs(config["kokoro"])), 6)

    def test_notebook_is_valid_and_has_no_outputs(self):
        for path in (ROOT / "notebooks").glob("*.ipynb"):
            for cell in json.loads(path.read_text(encoding="utf-8"))["cells"]:
                if cell["cell_type"] == "code":
                    self.assertEqual(cell["outputs"], [], path.name)


class RioplatenseTests(unittest.TestCase):
    def test_yeismo_and_seseo(self):
        self.assertEqual(adapt("ʎaʝoɟʝaɟo"), "ʃaʃoʃaʃo")
        self.assertEqual(adapt("θiθa"), "sisa")

    def test_keeps_glide_and_affricate(self):
        self.assertEqual(adapt("jelo ʧe"), "jelo ʧe")

    def test_lists_unknown_symbols_once_in_order(self):
        self.assertEqual(unknown_symbols("abzaqz", {"a": 1, "b": 2}), "zq")
        self.assertEqual(unknown_symbols("ab", {"a": 1, "b": 2}), "")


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
            rows = run("fake", [("voz", "")], phrases, 3, 10, out, fake_factory)
            with (out / "resultados.csv").open(encoding="utf-8-sig", newline="") as handle:
                saved = list(csv.DictReader(handle))

        self.assertEqual(len(rows), 6)
        self.assertEqual(len(saved), 6)
        self.assertEqual([r["estado"] for r in rows].count("fallo"), 3)
        self.assertEqual({r["seed"] for r in rows}, {10, 11, 12})
        self.assertEqual(rows[0]["segundos_audio"], 0.5)
        self.assertIn("repeticiones", saved[0])
        self.assertEqual(rows[0]["archivo"], "audio/fake_a_t1.wav")

    def test_variants_get_distinct_files_and_extra_columns(self):
        def factory(seed, voice, variant):
            base = fake_factory(seed, voice, variant)

            def synth(text, path):
                base(text, path)
                return {"fonemas": variant, "simbolos_desconocidos": ""}

            return synth

        phrases = [{"id": "a", "tipo": "t", "texto": "hola"}]
        jobs = [(v, x) for v in ("v1", "v2") for x in ("original", "rioplatense")]
        with tempfile.TemporaryDirectory() as tmp:
            rows = run("fake", jobs, phrases, 1, 10, Path(tmp), factory)

        self.assertEqual(len({r["archivo"] for r in rows}), 4)
        self.assertEqual(rows[0]["archivo"], "audio/fake_v1_original_a_t1.wav")
        self.assertEqual([r["fonemas"] for r in rows], [x for _, x in jobs])


if __name__ == "__main__":
    unittest.main()
