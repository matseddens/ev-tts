# EV-TTS

Pruebas reproducibles de síntesis de voz en español rioplatense. Motores previstos: **Piper**, **Kokoro** y **TTSLibre**.

Están configurados Piper (voz `es_AR-daniela-high`), Kokoro (tres voces en español) y TTSLibre (dos voces del modelo es-AR). Qué se probó de verdad está en [ESTADO.md](ESTADO.md).

> Antes de usar o compartir audios, leé [LICENSES.md](LICENSES.md). La licencia MIT cubre el código de este repo, no los motores, los modelos ni las voces.

## Correrlo en Kaggle

1. En tu cuenta de Kaggle, creá un notebook e importá [`notebooks/ev-tts-kaggle.ipynb`](notebooks/ev-tts-kaggle.ipynb).
2. Activá internet en la configuración del notebook. La CPU alcanza para esta prueba.
3. Ejecutá todas las celdas.
4. Descargá desde Output el archivo `piper_<fecha>.zip`.

## Correrlo en otra máquina

Necesita Python 3.9 o superior. Conviene usar un entorno virtual.

```sh
pip install -r requirements/piper.txt
python scripts/download_models.py --engine piper
python scripts/run_eval.py --engine piper --takes 3
```

La descarga del modelo pesa unos 114 MB.

## Kokoro

En Kaggle, importá [`notebooks/ev-tts-kokoro-kaggle.ipynb`](notebooks/ev-tts-kokoro-kaggle.ipynb) y seguí los mismos pasos. El archivo de salida es `kokoro_<fecha>.zip`.

En otra máquina necesita un entorno aparte con **Python 3.12**:

```sh
uv venv --python 3.12 .venv-kokoro
uv pip install --python .venv-kokoro torch==2.13.0 --index-url https://download.pytorch.org/whl/cpu
uv pip install --python .venv-kokoro -r requirements/kokoro.txt
```

Con ese entorno activado:

```sh
python scripts/download_models.py --engine kokoro
python scripts/run_eval.py --engine kokoro --takes 1
```

La descarga del modelo y las voces pesa unos 329 MB, sin contar torch y las demás dependencias.

La ronda exploratoria genera 120 audios: 20 frases, 3 voces y 2 variantes. Con `--voice` se limita a una voz.

| Variante | Fonemas |
|---|---|
| `original` | Los que produce espeak-ng en español (`es`) |
| `rioplatense` | Primero pasa las cifras a palabras ([`numeros.py`](scripts/numeros.py)). Después aplica yeísmo rehilado y seseo, y deshace las abreviaturas de diptongos pensadas para el inglés ([`rioplatense.py`](scripts/rioplatense.py)) |

La columna `texto_normalizado` muestra el texto que se convirtió a fonemas y la columna `fonemas`, lo que recibió el modelo. Si `simbolos_desconocidos` no está vacía, el modelo descartó esos símbolos al generar.

## TTSLibre

En Kaggle, importá [`notebooks/ev-tts-ttslibre-kaggle.ipynb`](notebooks/ev-tts-ttslibre-kaggle.ipynb). El archivo de salida es `ttslibre_<fecha>.zip`.

En otra máquina necesita Python 3.12 y git:

```sh
uv venv --python 3.12 .venv-ttslibre
uv pip install --python .venv-ttslibre torch==2.11.0 torchaudio==2.11.0 --index-url https://download.pytorch.org/whl/cpu
uv pip install --python .venv-ttslibre -r requirements/ttslibre.txt
```

Con ese entorno activado:

```sh
python scripts/download_models.py --engine ttslibre
python scripts/run_eval.py --engine ttslibre --takes 3
```

- La descarga trae el código de TTSLibre en un commit fijo, el modelo, dos voces y el vocoder Vocos: unos 162 MB, sin contar torch.
- Antes de cargar el modelo se comprueba que todos los archivos de pesos abran con el cargador seguro de torch. Vocos se carga desde los archivos verificados y no se descarga aparte.
- El modelo lee caracteres, así que las cifras se pasan a palabras antes de generar. La columna `simbolos_desconocidos` lista los caracteres que no están en su vocabulario.
- Hay dos variantes. `original` genera la frase entera con la duración que predice el modelo. `partido` parte las frases de más de 90 caracteres y acota la velocidad de cada pedazo a 7–10 caracteres por segundo ([`partir.py`](scripts/partir.py)). La columna `texto_normalizado` muestra los pedazos con la duración predicha y la usada. Con `--variant` se corre una sola.

## Voz propia: Piper ajustado con OpenSLR 61

Ajusta Piper (`piper1-gpl`) con una hablante del corpus argentino OpenSLR 61, partiendo de la voz `es_MX/ald/medium`. Todo lo fijo (hablante, checkpoint base con su hash, commit del entrenador y parámetros) está en [`config/voz.json`](config/voz.json).

En Kaggle, importá [`notebooks/ev-tts-piper-voz-kaggle.ipynb`](notebooks/ev-tts-piper-voz-kaggle.ipynb), activá **GPU T4** e internet, y lanzalo con **Save Version → Save & Run All**. Así corre sin depender del navegador. Con 2.000 épocas tarda unas 4 a 5 horas. Para una prueba corta, poné `EPOCAS = 10` en la celda de entrenamiento y corrélo en la sesión interactiva.

El notebook:

1. Instala `piper1-gpl` en un entorno aparte con Python 3.12.
2. Baja el índice y el ZIP de voces femeninas de OpenSLR (1,2 GB) y arma `metadata.csv` con [`preparar_voz.py`](scripts/preparar_voz.py).
3. Entrena y exporta a ONNX con [`entrenar_voz.py`](scripts/entrenar_voz.py). Si en la carpeta de trabajo ya hay un `last.ckpt`, sigue desde ahí.
4. Genera las 20 frases con 3 tomas (`run_eval.py --onnx`) y las transcribe con Whisper.

En Output quedan el modelo (`.onnx` y `.onnx.json`), el checkpoint, el log del entrenamiento y la corrida de evaluación. La voz resultante hereda la licencia CC BY-SA 4.0 del corpus: ver [LICENSES.md](LICENSES.md).

## Transcripción automática

[`scripts/transcribir.py`](scripts/transcribir.py) pasa cada toma por Whisper (`faster-whisper`), la compara con el texto y escribe `transcripciones.csv` con WER, CER y las palabras omitidas, agregadas o cambiadas. El notebook de TTSLibre ya lo corre al final.

```sh
uv venv --python 3.12 .venv-asr
uv pip install --python .venv-asr -r requirements/asr.txt
# Con GPU NVIDIA, además: -r requirements/asr-cuda.txt
python scripts/transcribir.py outputs/<corrida> --model large-v3-turbo
```

Whisper corrige según el contexto: WER 0 no garantiza buena pronunciación. Sirve para encontrar omisiones, repeticiones y palabras trabadas, no para aprobar tomas sin escucharlas.

## Qué entrega cada corrida

| Archivo | Contenido |
|---|---|
| `audio/` | Todas las tomas, sin selección |
| `resultados.csv` | Voz, variante, fonemas (en Kokoro), tiempo de síntesis, duración, RTF y hash por toma, más columnas vacías para la escucha |
| `entorno.json` | Commit, versiones de los paquetes principales, equipo, parámetros, memoria pico y cantidad de fallos |

- **RTF** es tiempo de síntesis dividido por duración del audio. Menor que 1 significa más rápido que tiempo real. No incluye la carga del modelo.
- **Memoria pico** es la del proceso completo. En Windows no se mide.
- Los tiempos solo se comparan entre corridas del mismo equipo.
- La semilla se fija con `onnxruntime.set_seed` en Piper y `torch.manual_seed` en Kokoro. No garantiza audios idénticos entre equipos o versiones. Las dependencias transitivas no están fijadas.

## Pruebas

No usan red ni modelos:

```sh
python -m unittest discover -s tests -v
```

## Estructura

```text
config/        versiones, revisiones, hashes y parámetros por motor
data/          las 20 frases de prueba
requirements/  dependencias por motor
scripts/       descarga verificada y evaluación
notebooks/     notebook de Kaggle
tests/         pruebas sin red
```

Los pesos y los resultados no se guardan en git.
