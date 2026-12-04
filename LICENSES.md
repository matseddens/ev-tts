# Licencias de componentes de terceros

Este es un registro de lo que declara cada fuente, consultado el 2026-12-01. **No es un dictamen jurídico.** La licencia MIT de [LICENSE](LICENSE) cubre solo el código de este repo.

| Componente | Qué declara la fuente | Fuente |
|---|---|---|
| Paquete `piper-tts` 1.8.0 | GPL-3.0-or-later | [PyPI](https://pypi.org/project/piper-tts/1.8.0/), [código](https://github.com/OHF-Voice/piper1-gpl) |
| Repositorio de voces `rhasspy/piper-voices` | Etiqueta general MIT | [Hugging Face](https://huggingface.co/rhasspy/piper-voices) |
| Datos declarados de Daniela (OpenSLR 61) | CC BY-SA 4.0 | [Ficha de Daniela](https://huggingface.co/rhasspy/piper-voices/blob/main/es/es_AR/daniela/high/MODEL_CARD), [OpenSLR 61](https://www.openslr.org/61/) |
| Voz base `en_US-lessac-high` | Sus datos usan la licencia de Blizzard 2013, **solo para investigación** y con exclusión de usos comerciales | [Ficha de lessac](https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/lessac/high/MODEL_CARD), [licencia](https://www.cstr.ed.ac.uk/projects/blizzard/2013/lessac_blizzard2013/license.html) |

La ficha de Daniela dice que se ajustó (*finetuned*) a partir de `lessac`.

## Pendiente de resolver

No está determinado si las restricciones de los datos de `lessac` alcanzan a los pesos de Daniela o a los audios que genera. La etiqueta MIT del repositorio de voces no responde esa pregunta.

Mientras siga pendiente, este proyecto aplica estas reglas:

| Uso de Daniela | Estado |
|---|---|
| Evaluación e investigación no comercial | En uso para esta prueba |
| Uso comercial | No habilitado |
| Entrenamiento o destilación con sus audios | No habilitado |
| Redistribución de pesos o audios | No habilitada |

El repo no incluye pesos ni audios: cada persona descarga el modelo de su fuente original.

## Kokoro

Consultado el 2026-12-01.

| Componente | Qué declara la fuente | Fuente |
|---|---|---|
| Pesos `hexgrad/Kokoro-82M`, incluidas las voces del repositorio | Apache-2.0 | [Ficha](https://huggingface.co/hexgrad/Kokoro-82M) |
| Código `hexgrad/kokoro` | Apache-2.0 | [GitHub](https://github.com/hexgrad/kokoro) |
| Paquete `misaki` (texto a fonemas) | Apache | [PyPI](https://pypi.org/project/misaki/) |
| `phonemizer-fork`, usado para el español | GPL-3.0-or-later | [PyPI](https://pypi.org/project/phonemizer-fork/) |
| espeak-ng, cargado mediante `espeakng-loader` | Pendiente de verificar | [PyPI](https://pypi.org/project/espeakng-loader/) |
| Datos de entrenamiento | Según la ficha: audio permisivo o sin copyright, incluido audio sintético de TTS cerrados de grandes proveedores. Atribuye CC BY a Koniwa y SIWIS | [Ficha](https://huggingface.co/hexgrad/Kokoro-82M) |

Lo de los datos es una declaración del autor. La ficha no identifica a los proveedores del audio sintético ni el origen de las voces en español. Antes de entrenar o destilar con audios de Kokoro, hay que auditar esto.

## TTSLibre

Consultado el 2026-12-01.

| Componente | Qué declara la fuente | Fuente |
|---|---|---|
| Código `franciscocarloserra/ttslibre` | MIT | [GitHub](https://github.com/franciscocarloserra/ttslibre) |
| Pesos, voicepacks y muestras `ttslibre-poc-es-ar` | CC BY-SA 4.0, porque los datos de entrenamiento (OpenSLR 61) lo son | [Ficha](https://huggingface.co/FranciscoCarlosErra/ttslibre-poc-es-ar), [auditoría del autor](https://github.com/franciscocarloserra/ttslibre/blob/main/docs/LICENSES.md) |
| Vocoder `charactr/vocos-mel-24khz`, que el código descarga al ejecutar | MIT | [Hugging Face](https://huggingface.co/charactr/vocos-mel-24khz) |

- El README del repo presenta como objetivo pesos y datos CC0. **Este checkpoint no lo es**: es CC BY-SA 4.0. Share-Alike pide publicar bajo la misma licencia lo que se derive de estos pesos; falta revisar qué implica para un modelo propio ajustado a partir de ellos.
- Los voicepacks se arman con un clip de referencia de 5 a 10 segundos. Usar la voz de una persona real requiere su consentimiento (ver `02-Corpus-y-trazabilidad-juridica` en las notas).
- Es una prueba de concepto de un solo autor, sin evaluar a fondo (ver `ESTADO.md`).
- `vocos` y `encodec` (dependencias del vocoder): licencias de los paquetes pendientes de verificar.

## Voz ajustada con `arf_03397` (Piper)

Consultado el 2026-12-04. No es un dictamen jurídico.

| Componente | Qué declara la fuente | Fuente |
|---|---|---|
| Datos: OpenSLR 61, hablante `arf_03397` | CC BY-SA 4.0 (Google, 2018-2019) | [OpenSLR 61](https://www.openslr.org/61/) |
| Checkpoint base `es_MX/ald/medium` | Datos Unlicense; la ficha dice que se ajustó desde `rdh` (nl_BE, CC0) | [Ficha](https://huggingface.co/datasets/rhasspy/piper-checkpoints/blob/40679802697225ead63001f111356d121fad4b2a/es/es_MX/ald/medium/MODEL_CARD) |
| Entrenador `piper1-gpl` | GPL-3.0-or-later | [GitHub](https://github.com/OHF-Voice/piper1-gpl) |

A diferencia de Daniela, esta cadena no pasa por `lessac`. Por la cláusula ShareAlike, la voz resultante y lo que se derive de ella deben publicarse con CC BY-SA 4.0 y citar OpenSLR 61. El repo no incluye los pesos ni los audios.

Cita pedida por OpenSLR 61: Guevara-Rukoz et al., «Crowdsourcing Latin American Spanish for Low-Resource Text-to-Speech», LREC 2020, pp. 6504-6513.
