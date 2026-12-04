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

from download_models import file_url, verify  # noqa: E402
from numeros import normalize_numbers, number_to_words  # noqa: E402
from partir import split_text, target_seconds  # noqa: E402
from rioplatense import adapt, unknown_symbols  # noqa: E402
from run_eval import build_jobs, run  # noqa: E402
import entrenar_voz  # noqa: E402
import preparar_voz  # noqa: E402
import transcribir  # noqa: E402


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
        for name in ("piper", "kokoro", "ttslibre"):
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

    def test_every_voice_is_downloaded(self):
        config = load("config", "engines.json")
        for name in ("kokoro", "ttslibre"):
            paths = {spec["path"] for spec in config[name]["files"]}
            for voice in config[name]["voices"]:
                self.assertIn(f"voices/{voice}.pt", paths, name)

    def test_downloaded_basenames_do_not_collide(self):
        for name, engine in load("config", "engines.json").items():
            names = [Path(spec["path"]).name for spec in engine.get("files", [])]
            self.assertEqual(len(names), len(set(names)), name)

    def test_ttslibre_code_and_vocoder_are_pinned(self):
        engine = load("config", "engines.json")["ttslibre"]
        self.assertEqual(len(engine["code"]["commit"]), 40)
        vocoder = [s for s in engine["files"] if s.get("repo") == "charactr/vocos-mel-24khz"]
        self.assertEqual({s["path"] for s in vocoder}, {"config.yaml", "pytorch_model.bin"})
        for spec in vocoder:
            self.assertEqual(len(spec["revision"]), 40)
            self.assertIn(f"/charactr/vocos-mel-24khz/resolve/{spec['revision']}/", file_url(engine, spec))
        model = next(s for s in engine["files"] if s["path"] == "ttl.pt")
        self.assertIn(f"/{engine['source_repo']}/resolve/{engine['revision']}/ttl.pt", file_url(engine, model))

    def test_jobs_per_engine(self):
        config = load("config", "engines.json")
        self.assertEqual(build_jobs(config["piper"]), [("es_AR-daniela-high", "")])
        self.assertEqual(len(build_jobs(config["kokoro"])), 6)
        self.assertEqual(build_jobs(config["ttslibre"]), [
            ("arf_00295", "original"), ("arf_00295", "partido"),
            ("arm_06136", "original"), ("arm_06136", "partido"),
        ])

    def test_notebook_cells_import_path_before_using_it(self):
        # La celda de Whisper falló en Kaggle por usar Path sin importarlo.
        for path in (ROOT / "notebooks").glob("*.ipynb"):
            imported = False
            for cell in json.loads(path.read_text(encoding="utf-8"))["cells"]:
                if cell["cell_type"] != "code":
                    continue
                source = "".join(cell["source"])
                imported = imported or "from pathlib import Path" in source
                if "Path(" in source:
                    self.assertTrue(imported, f"{path.name}: usa Path sin importarlo")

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

    def test_expands_english_diphthong_shorthand(self):
        # Cadenas tomadas de la corrida kokoro_20261201T164228Z.
        self.assertEqual(adapt("βˌAntitɾˈes"), "βˌeintitɾˈes")
        self.assertEqual(adapt("ˌasAtˈunas"), "ˌaseitˈunas")
        self.assertEqual(adapt("ˌitusIŋɡˈo"), "ˌitusaiŋɡˈo")
        self.assertEqual(adapt("ˈOWQYS"), "ˈouauouois")

    def test_replaces_lax_vowels(self):
        self.assertEqual(adapt("ˈoɪ reʊnjˈon"), "ˈoi reunjˈon")

    def test_lists_unknown_symbols_once_in_order(self):
        self.assertEqual(unknown_symbols("abzaqz", {"a": 1, "b": 2}), "zq")
        self.assertEqual(unknown_symbols("ab", {"a": 1, "b": 2}), "")


class NumberTests(unittest.TestCase):
    def test_integers(self):
        cases = {
            0: "cero", 16: "dieciséis", 21: "veintiuno", 23: "veintitrés", 45: "cuarenta y cinco",
            100: "cien", 101: "ciento uno", 500: "quinientos", 1000: "mil",
            1250: "mil doscientos cincuenta", 2027: "dos mil veintisiete",
            21000: "veintiún mil", 31000: "treinta y un mil", 1000000: "un millón",
            2000001: "dos millones uno",
        }
        for number, words in cases.items():
            with self.subTest(number):
                self.assertEqual(number_to_words(number), words)

    def test_phrases_from_the_test_set(self):
        self.assertEqual(
            normalize_numbers("El turno es el 23 de marzo de 2027 a las 15:45."),
            "El turno es el veintitrés de marzo de dos mil veintisiete a las quince cuarenta y cinco.",
        )
        self.assertEqual(
            normalize_numbers("Son 1.250 pesos y el código es 4, 0, 7, 9."),
            "Son mil doscientos cincuenta pesos y el código es cuatro, cero, siete, nueve.",
        )

    def test_clock_decimals_and_leading_zeros(self):
        self.assertEqual(normalize_numbers("15:00 y 9:05"), "quince y nueve cero cinco")
        self.assertEqual(normalize_numbers("Mide 3,5 metros"), "Mide tres coma cinco metros")
        self.assertEqual(normalize_numbers("clave 007"), "clave cero cero siete")

    def test_leaves_too_large_numbers_and_plain_text(self):
        self.assertEqual(normalize_numbers("1234567890"), "1234567890")
        self.assertEqual(normalize_numbers("Dale."), "Dale.")


class VoiceTrainingTests(unittest.TestCase):
    def test_config_pins_base_and_trainer(self):
        voice = load("config", "voz.json")
        self.assertRegex(voice["base"]["sha256"], r"^[0-9a-f]{64}$")
        self.assertRegex(voice["base"]["revision"], r"^[0-9a-f]{40}$")
        self.assertRegex(voice["entrenador"]["commit"], r"^[0-9a-f]{40}$")
        self.assertTrue(voice["base"]["archivo"].endswith(".ckpt"))
        self.assertEqual(voice["entrenamiento"]["sample_rate"], 22050)

    def test_index_keeps_only_the_speaker(self):
        with tempfile.TemporaryDirectory() as tmp:
            index = Path(tmp) / "line_index_female.tsv"
            index.write_text(
                "arf_03397_001\tHola,  qué tal\narf_03398_002\tOtra\narf_03397_003\tChau\n",
                encoding="utf-8",
            )
            rows = preparar_voz.read_index(index, "arf_03397")
        self.assertEqual(rows, [("arf_03397_001", "Hola, qué tal"), ("arf_03397_003", "Chau")])
        self.assertEqual(preparar_voz.metadata_lines(rows), ["arf_03397_001.wav|Hola, qué tal", "arf_03397_003.wav|Chau"])
        with self.assertRaises(ValueError):
            preparar_voz.metadata_lines([("x", "a|b")])

    def test_train_command_warmstarts_or_resumes(self):
        voice = load("config", "voz.json")
        fresh = entrenar_voz.train_command(voice, Path("/d"), Path("/w"), Path("/w/base.ckpt"), 10)
        self.assertIn("--model.warmstart_ckpt", fresh)
        self.assertNotIn("--ckpt_path", fresh)
        self.assertEqual(fresh[fresh.index("--trainer.max_epochs") + 1], "10")
        self.assertEqual(fresh[fresh.index("--model.mos_metric") + 1], "none")
        # Sin UTMOS hay que usar el lanzador que saca el checkpoint por val_mos.
        self.assertTrue(fresh[1].endswith("piper_fit.py"))
        self.assertEqual(fresh[fresh.index("--data.espeak_voice") + 1], "es-419")
        # Con 10 épocas tiene que validar al menos una vez, o no se guarda last.ckpt.
        self.assertEqual(fresh[fresh.index("--trainer.check_val_every_n_epoch") + 1], "10")
        full = entrenar_voz.train_command(voice, Path("/d"), Path("/w"), Path("/w/base.ckpt"), 2000)
        self.assertEqual(full[full.index("--trainer.check_val_every_n_epoch") + 1], "50")
        resumed = entrenar_voz.train_command(voice, Path("/d"), Path("/w"), None, 10, resume=Path("/w/last.ckpt"))
        self.assertIn("--ckpt_path", resumed)
        self.assertNotIn("--model.warmstart_ckpt", resumed)

    def test_last_progress_reads_rewritten_bar(self):
        text = "INFO algo\nEpoch 3/9: 10%|#  \rEpoch 3/9: 50%|##### loss=1\r"
        self.assertEqual(entrenar_voz.last_progress(text), "Epoch 3/9: 50%|##### loss=1")
        self.assertEqual(entrenar_voz.last_progress("solo log\n"), "solo log")


class SplitTests(unittest.TestCase):
    def test_short_and_medium_phrases_stay_whole(self):
        self.assertEqual(split_text("Dale."), [("Dale.", 0.0)])
        text = normalize_numbers("El turno es el 23 de marzo de 2027 a las 15:45.")
        self.assertEqual(split_text(text), [(text, 0.0)])

    def test_splits_sentences_and_long_clauses(self):
        self.assertEqual(
            [p for p, _ in split_text("Ella preguntó: ¿venís mañana? Y él contestó: ni loco.")],
            ["Ella preguntó: ¿venís mañana?", "Y él contestó: ni loco."],
        )
        f20 = load("data", "frases.es-AR.json")[19]["texto"]
        pieces = split_text(f20)
        self.assertEqual(" ".join(p for p, _ in pieces), f20)
        self.assertEqual(len(pieces), 3)
        self.assertEqual(pieces[-1][1], 0.0)
        self.assertTrue(pieces[2][0].startswith("y la noche"))

    def test_does_not_split_tens_and_units(self):
        for piece, _ in split_text("cuarenta y cinco " * 12):
            self.assertFalse(piece.startswith("y "), piece)

    def test_target_duration_is_clamped_to_speaking_rate(self):
        self.assertAlmostEqual(target_seconds("Dale.", 3.2), 4 / 7.0)
        self.assertAlmostEqual(target_seconds("a" * 100, 3.0), 10.0)
        self.assertEqual(target_seconds("a" * 40, 5.0), 5.0)


class CudaLibsTests(unittest.TestCase):
    def _run(self, env):
        from unittest import mock

        calls = []
        with mock.patch.object(transcribir.os, "name", "posix"),                 mock.patch.object(transcribir, "nvidia_lib_dirs", return_value=["/x/cublas/lib", "/x/cudnn/lib"]),                 mock.patch.dict(transcribir.os.environ, env, clear=True),                 mock.patch.object(transcribir.os, "execve", side_effect=lambda *a: calls.append(a)):
            transcribir.enable_cuda_libs()
        return calls

    def test_linux_relaunches_once_with_library_path(self):
        calls = self._run({"LD_LIBRARY_PATH": "/usr/lib"})
        self.assertEqual(len(calls), 1)
        env = calls[0][2]
        self.assertEqual(env["LD_LIBRARY_PATH"], "/x/cublas/lib:/x/cudnn/lib:/usr/lib")
        self.assertEqual(env["EVTTS_CUDA_REEXEC"], "1")

    def test_linux_does_not_relaunch_twice(self):
        self.assertEqual(self._run({"EVTTS_CUDA_REEXEC": "1"}), [])
        self.assertEqual(self._run({"LD_LIBRARY_PATH": "/x/cublas/lib:/x/cudnn/lib"}), [])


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
