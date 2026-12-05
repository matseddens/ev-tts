# Estado del trabajo

Actualizado: 2026-12-05

## Para retomar

Traé los cambios, leé este archivo y seguí por «Próximo paso». Al cerrar un bloque, actualizalo y hacé commit y push.

## Hecho

- Estructura del repo, configuración fija de Piper, 20 frases, descarga verificada, evaluación y notebook de Kaggle.
- Revisión inicial de licencias de Piper y Daniela ([LICENSES.md](LICENSES.md)).
- Pruebas sin red, con un sintetizador falso.

## Primera corrida real: Piper en Kaggle (2026-12-01)

Commit `37e9952`, sesión nueva, acelerador None (CPU), 4 núcleos informados, Python 3.13.18, `piper-tts` 1.8.0, `onnxruntime` 1.32.0, `numpy` 2.1.3.

| Medida | Resultado |
|---|---|
| Generaciones | 60, sin errores ni audios vacíos |
| RTF | media 0,569; mediana 0,566; mínimo 0,554; máximo 0,599 |
| Síntesis / audio (sumas) | 89,0 s / 156,3 s |
| Memoria pico del proceso | 580,6 MB |
| Tomas | las 3 de cada una de las 20 frases tienen hashes distintos |

«Sin errores» no dice nada sobre la calidad. Primera impresión de escucha: «suenan bien», sin conteo de fallos ni evaluación por toma.

Resultados: en el Google Drive privado de quien mantiene el proyecto, carpeta `EV-TTS`, con su `INDICE.md`. No hacen falta para ejecutar nada.

## Kokoro: revisión de fuentes (2026-12-01)

La revisión fue solo de metadatos y código. La corrida posterior está en la sección siguiente.

**Preparado en el repo:** configuración con hashes, `requirements/kokoro.txt` (`torch` 2.13.0 de CPU y `transformers` 4.57.6, elegidos sin probar), reglas rioplatenses (`scripts/rioplatense.py`), evaluación y notebook propio con Python 3.12. Ronda exploratoria: 3 voces x 2 variantes x 20 frases, una toma. Al correrla, revisar en la columna `fonemas` qué emite espeak-ng en f03, f04 y f05 (yeísmo y hielo/yerba).

**Fijar**
- Pesos: `hexgrad/Kokoro-82M`, revisión `f3ff3571791e39611d31c381e3a41a3af07b4987`; `kokoro-v1_0.pth`, 327 MB.
- Código leído: `hexgrad/kokoro`, commit `dfb907a02bba8152ca444717ca5d78747ccb4bec`.
- Paquetes publicados: `kokoro` 0.9.4 y `misaki` 0.9.4.
- Voces en español: `ef_dora`, `em_alex`, `em_santa` (unos 523 KB cada una). La ficha no las presenta como rioplatenses.

**Bloqueo de Python:** `kokoro` 0.9.4 y `misaki` 0.9.4 en PyPI piden Python menor que 3.13, y Kaggle usó 3.13.18. El commit leído de `kokoro` admite 3.13, pero sigue dependiendo de `misaki`. Propuesta sin probar: un entorno aparte con Python 3.12.

**Fonemas:** el español usa espeak-ng `es` (`lang_code='e'`). El vocabulario incluye `ʃ ʒ ʧ ɲ ɾ r x h β ð ɣ ŋ`. Se puede pasar una cadena de fonemas (`generate_from_tokens`). `KModel.forward` descarta sin avisar los símbolos que no conoce: hay que comprobarlos antes. Que un símbolo exista no demuestra que suene bien.

**Controles según el código**

| Control | Estado |
|---|---|
| Velocidad | Nativo (`speed`), global por fragmento |
| Fonemas | Nativo |
| Duración por símbolo | Se calcula y se devuelve (`pred_dur`); imponerla requiere modificar `forward_with_tokens` |
| F0 y energía | Curvas internas (`F0_pred`, `N_pred`); cambiarlas requiere modificar el mismo método |
| Pausas | Sin parámetro propio; falta probar puntuación y duración de silencios |
| Emoción | No hay parámetro |
| Voz nueva desde audio | La ficha dice que el codificador no se publicó |

**Otros:** para español, el código avisa que no divide solo los textos largos. Los pesos se cargan con `torch.load(weights_only=True)`.

## Primera corrida real: Kokoro en Kaggle (2026-12-01)

Commit `6cfc955`, notebook nuevo, acelerador None (CPU). El entorno con Python 3.12 y las dependencias fijadas se instaló y generó audio.

- Dos corridas del mismo commit, cada una con 120 generaciones (20 frases x 3 voces x 2 variantes, una toma) y sin errores. El ZIP de la primera (`kokoro_20261201T155248Z.zip`) no se guardó y se perdió al apagarse la sesión. Se conserva el de la segunda: `kokoro_20261201T164228Z.zip`.
- Segunda corrida: Python 3.12.3, `torch` 2.13.0+cpu, `transformers` 4.57.6, `numpy` 2.5.5. RTF media 0,662 (mínimo 0,623; máximo 0,782). Síntesis 264,8 s para 400,6 s de audio. Memoria pico 2.066,2 MB.
- En 18 de los 60 pares (f07, f08, f10, f11, f12 y f17) ambas variantes recibieron los mismos fonemas, pero ningún par dio audios idénticos. Causa sin verificar: no atribuir esas diferencias a la adaptación.
- Fonemas revisados en pantalla con `ef_dora` en la primera corrida: en f03 y f04, `original` usa `ʎ` y `rioplatense` usa `ʃ`; «yo» y «yerba» también pasan a `ʃ`. En f05, «hielo» conserva `j`. En f01 y f02, `θ` pasa a `s`.
- El modelo descarta `¿` y `¡` (frases f09, f10, f11 y f19 en la salida). Los signos de cierre no aparecieron en los avisos.
- **Escucha, primera impresión:** Kokoro suena «un poco más raro, pero con más calidad que Piper», y el acento argentino «suena raro por momentos». No se registró qué voz, variante o frases; no hubo conteo de fallos.

### Corrección posterior a esa corrida

- misaki escribe algunos diptongos con letras pensadas para el inglés (por ejemplo, «ei» como `A` y «ai» como `I`), también en español. El modelo las acepta sin aviso. Afectaban a f14, f16 y f18, entre otras. La variante `rioplatense` ahora las expande y reemplaza `ɪ ʊ` por `i u`.
- «1.250» se transcribía como «uno» seguido de «doscientos cincuenta». La variante `rioplatense` ahora pasa las cifras a palabras antes de generar fonemas. Sin concordancia con el sustantivo.
- Respecto de la corrida guardada, deberían cambiar los fonemas de `rioplatense` en f06, f14, f15, f16, f18 y f20. `original` no cambia.
- No está demostrado que esto explique el acento raro: la entonación y las voces pueden influir.

### Corrida con la corrección (commit `212cc26`)

- `kokoro_20261201T183448Z.zip`: 120 generaciones sin errores, sin mayúsculas en los fonemas de `rioplatense`. Memoria pico 2.114 MB. RTF media 0,828 (mínimo 0,777; máximo 0,994), más alta que en la corrida anterior; causa sin verificar.
- Fonemas distintos respecto de la corrida anterior solo en f06, f14, f15, f16, f18 y f20 de `rioplatense`.
- Las 60 tomas `original` son idénticas byte a byte a las de la corrida anterior: en estas dos corridas, la misma semilla y el mismo orden repitieron el audio.
- En `rioplatense` solo 22 de 60 tomas son idénticas, aunque cambiaron los fonemas de 18. Hipótesis sin verificar: el modelo usa números aleatorios y el audio de una frase depende de lo generado antes con la misma semilla.
- Escucha parcial: f18, «ok dentro de lo que es el estándar de Kokoro, no hay errores» (no se indicó voz ni variante). El resto sigue sin evaluación completa. Todavía no se copió a Drive.
- El ZIP está en la carpeta `EV-TTS` de Drive. El conector de Drive no admite archivos de más de 10 MB; se copió con Drive para escritorio.

## Dirección acordada (2026-12-01)

Según lo escuchado, el acento rioplatense «está bien». Lo que falta es mejorar la calidad de la voz (el timbre) y sumar expresividad. Eso apunta a **ajustar un modelo con datos propios** y no a seguir cambiando fonemas.

## TTSLibre: revisión de fuentes (2026-12-01)

Solo lectura. **No se instaló ni se ejecutó.**

- Código: `franciscocarloserra/ttslibre`, commit `04230ce0cdcf732b7d02d5551277ae4440978387`, rama `main`, un solo autor y muy activo. Pesos: `FranciscoCarlosErra/ttslibre-poc-es-ar`, revisión `2c2f4308c8ba995b71c6a5cf3b116398a8a0558e`.
- Archivos: `ttl.pt` 79.379.124 B (sha256 `2f178b5c…135f`), `ae.pt` 27.777.860 B (`84b56a68…63f2`), `latent_stats.pt`, `vocab.json`, `config.json`, seis voicepacks. Vocoder externo `charactr/vocos-mel-24khz` (MIT), revisión `0feb3fdd929bcd6649e0e7c5a688cf7dd012ef21`, que el código baja al ejecutar como `pytorch_model.bin`.
- **Receta de entrenamiento incluida** (`experiments/20-scaling/014-spanish-8h-openslr61`: `train.py`, `prepare.py`, `encode.py`, `export.py`, `eval.py`). Entrenado desde cero con 8 h de OpenSLR 61 en una RTX 3090, 5 h 13 min, 4,1 GB de VRAM pico, 19,8 M de parámetros. Hay experimentos posteriores (mezcla español-inglés y trilingüe) que no revisé.
- Controles según el código: `steps`, `cfg`, `duration_scale`, voz a partir de un clip de 5 a 10 s o de un voicepack, y vectores de estilo editables y mezclables (experimento 013). No tiene control de emoción.
- Calidad medida por el autor: el checkpoint se eligió con una prueba de 5 frases. Del WER sobre todo el conjunto de validación solo se midió el checkpoint de 1 h (media 0,88); el publicado no se midió. Las 48 muestras de la ficha son la mejor de tres tomas.
- **Seguridad:** `synth.py` y `train.py` usan `torch.load` sin `weights_only` explícito. Con torch 2.6 o posterior el valor por defecto es seguro; la ficha dice haberlo probado con torch 2.10. Habría que pasar `weights_only=True` en nuestro código. El vocoder se carga desde un `.bin` de terceros.
- **Documentación desactualizada:** la ficha manda a `experiments/014-spanish-8h-openslr61/` y el experimento está en `experiments/20-scaling/014-spanish-8h-openslr61/`.
- Entorno probado por el autor: Python 3.12 y torch 2.10.

**Preparado en el repo (2026-12-02, sin ejecutar):** configuración con hashes del modelo, dos voces (`arf_00295` y `arm_06136`) y el vocoder; descarga del código en el commit fijado; evaluación con 3 tomas; notebook propio con Python 3.12, `torch` y `torchaudio` 2.11.0 de CPU y `vocos` 0.1.0, elegidos sin probar. Las cifras se pasan a palabras. Parámetros de la ficha: 16 pasos, cfg 2,0, duración 1,0.

## Primera corrida real: TTSLibre en Kaggle (2026-12-02)

Corrida `ttslibre_20261202T172419Z`, commit `dee0f8a`, CPU de 4 núcleos, Python 3.12.3, `torch` 2.11.0 de CPU, `vocos` 0.1.0, `encodec` 0.1.1.

- 120 tomas (20 frases x 2 voces x 3 tomas), 0 fallos, 0 caracteres fuera del vocabulario. Todos los archivos de pesos abrieron con el cargador seguro y los hashes coincidieron.
- RTF mediano: 0,33 (`arf_00295`) y 0,35 (`arm_06136`); máximo 0,48. Memoria pico del proceso: 2,8 GB. Es más rápido que Piper (0,57) y Kokoro (0,66) en la misma clase de equipo, pero los tiempos no se comparan entre sesiones distintas.
- Las tres tomas de cada frase tienen **la misma duración** y audio distinto: la semilla cambia el sonido, no el ritmo.
- **Recorte:** 31 tomas tienen muestras al tope al guardar (23 de `arf_00295`, 8 de `arm_06136`), como mucho 68 muestras por toma (f18 toma 3 de `arf_00295`). El modelo genera valores fuera de ±1 y el script los recorta. Falta oír si se nota; si se nota, normalizar el pico antes de guardar.
- Escucha inicial: «bastantes errores».

### Transcripción automática (2026-12-02)

Whisper `large-v3` en la RTX 3060, con [`scripts/transcribir.py`](scripts/transcribir.py). Compara cada toma con el texto esperado después de pasar cifras a palabras y sacar tildes y puntuación. El resultado queda en `transcripciones.csv` dentro de la carpeta de la corrida.

- WER medio: 0,35 (`arf_00295`) y 0,33 (`arm_06136`). Tomas sin diferencias: 21 y 26 de 60. Con WER de 0,3 o más: 19 y 17.
- **Bien en las 6 tomas o casi:** f01, f04, f10, f17 y f18 (frases medianas, sin nombres raros).
- **f20 (la frase larga) sale ininteligible en las 6 tomas**, con WER de 0,73 a 0,83.
- **Frases muy cortas:** «Dale.» se oye como «dale, dale, dale» o «vale, vale, vale» en las 6 tomas. f11 («¡Qué alegría verte!») y f13 («No, gracias.») también salen con palabras repetidas o inventadas.
- También fallan f19 (diálogo con pregunta), f15 (dígitos sueltos), f16 (nombres propios, peor en la voz femenina) y f02, f05, f07 (palabras cambiadas).

**Causa probable: la duración.** El código fijado (`synth.py`, línea 86) predice **una sola duración para toda la frase** y genera esa cantidad de cuadros. La predicción tira al promedio:

| Frase | TTSLibre | Kokoro (misma frase) |
|---|---|---|
| f12 «Dale.» | 3,2 s | 0,8 s |
| f13 «No, gracias.» | 3,4 s | 1,2 s |
| f11 «¡Qué alegría verte!» | 4,0 s | 1,5 s |
| f20 (35 palabras) | 9,7 s | 10,5 s |

A las frases cortas les sobra tiempo y el modelo lo llena repitiendo. A la larga le falta y comprime. `duration_scale` es un factor global y no corrige las dos cosas a la vez.

**Límites de esta medición:** Whisper corrige lo que oye según el contexto, así que WER 0 no garantiza buena pronunciación. En audios muy cortos con silencio Whisper también puede inventar repeticiones; que «dale, dale, dale» aparezca en las 6 tomas y que el audio dure 3,2 s hace pensar que la repetición está en el audio, pero falta confirmarlo de oído.

### Cómo lo usan otros (revisado 2026-12-02)

- **El autor** muestra en la ficha 48 muestras, todas buenas, pero: son frases de 7 a 11 palabras parecidas a las del entrenamiento (clips de OpenSLR 61, mediana 4,9 s), y de cada par voz-frase publicó **la mejor de 3 tomas** filtrada con Whisper (WER ≤ 0,1). El WER sobre todo el conjunto de validación del checkpoint publicado no se midió. El checkpoint final (5h13m) daba peor que el publicado (5h04m): los resultados son ruidosos.
- **Nuestra configuración coincide con la del autor:** mismo código, pesos, vocabulario (sale del checkpoint), 16 pasos, cfg 2,0 y duración 1,0. Los errores no son de instalación.
- **Supertonic**, la arquitectura que TTSLibre replica, también predice una sola duración por frase. Su código oficial (`supertone-inc/supertonic`, `py/helper.py`) parte el texto en oraciones de hasta 300 caracteres, genera cada una por separado y las une con 0,3 s de silencio. TTSLibre no hace eso.
- **Otro usuario:** `guauUY/guau-packs` publica un paquete con 7 voces de TTSLibre para una app es-AR. Su código es privado: no se sabe cómo parte el texto ni si elige tomas.
- Repo de TTSLibre: sin issues, 2 forks sin cambios propios, último cambio 2026-09-30. Los modelos posteriores (016 es-en, 017 es-en-de) usan menos horas de español.

### Variante «partido» (preparada 2026-12-02)

Siguiendo a Supertonic: [`scripts/partir.py`](scripts/partir.py) parte las frases de más de 90 caracteres (oraciones, después comas, después antes de una conjunción) y une los pedazos con 0,3 / 0,15 / 0,05 s de silencio. Cada pedazo conserva la duración predicha si su velocidad queda entre 7 y 10 caracteres por segundo; si no, se lleva al borde. El rango sale de las tomas sin errores de la primera corrida (7,1 a 9,9). Con esto «Dale.» pasa de 3,4 a 0,6 s y f20 se parte en 3 pedazos.

### Corrida `ttslibre_20261203T125935Z` (Kaggle, commit `b7beb11`)

240 tomas (20 frases x 2 voces x 2 variantes x 3 tomas), 0 fallos. Transcritas con Whisper `large-v3` en la RTX 3060, el mismo modelo que la primera corrida.

- **La variante `original` repitió la primera corrida byte a byte:** los 120 audios tienen el mismo hash en dos sesiones distintas de Kaggle. Mismo commit, semillas y versiones dan los mismos audios.
- RTF mediano: 0,41 en las dos variantes (esta sesión fue más lenta que la del 2026-12-02). Memoria pico 2,8 GB.

| Voz | WER medio original → partido | Tomas con WER ≥ 0,3 |
|---|---|---|
| `arf_00295` | 0,354 → 0,266 | 19 → 19 de 60 |
| `arm_06136` | 0,332 → 0,208 | 17 → 14 de 60 |

| Frase | original | partido | Qué cambió |
|---|---|---|---|
| f20 (la larga) | 0,78 | **0,14** | Partida en 3 pedazos. Pasa de ininteligible a entendible, con errores sueltos |
| f12 «Dale.» | 2,33 | 1,00 | Ya no repite. Whisper la transcribe «Gracias.» en las 6 tomas |
| f13 «No, gracias.» | 0,42 | 0,50 | Whisper la transcribe «Gracias.» en las 6 tomas |
| f11 «¡Qué alegría verte!» | 1,28 | 0,78 | Mejor, sigue mal en 4 de 6 |
| f19 (diálogo) | 0,39 | 0,28 | Partida en 2 oraciones |
| f09 | 0,10 | 0,27 | Se aceleró de 4,6 a 7 caracteres por segundo |
| f14 | 0,04 | 0,21 | Se desaceleró a 10 car./s, más lento que en `original` (10,4–11), donde salía bien |

- f01 a f08 dan igual en las dos variantes: hasta ahí los audios son los mismos.
- f10, f15, f16 y f17 cambian entre ±0,1 sin que cambie su duración: es ruido del azar, porque la semilla se fija una vez por voz y variante y los pedazos extra de las frases anteriores consumen números aleatorios distintos.
- **«Gracias.» es una alucinación conocida de Whisper en español** con audios muy cortos. En f12 y f13 Whisper no sirve como medida: hay que escucharlas.
- Lectura: partir las frases largas funciona. El límite de 10 car./s es bajo (f14 empeoró); el de 7 no está claro con una sola frase (f09).

**Whisper en Kaggle:** la celda falló primero por un error mío (usaba `Path` sin importarlo; corregido en `07b7003`, con prueba). Corregida, funciona, pero en CPU `large-v3-turbo` hace unas 3 tomas por minuto: más de una hora para 240. Se cortó y se transcribió en la 3060.

**Whisper en la GPU T4 de Kaggle (2026-12-03, commit `90063f2`):** con el acelerador GPU T4 activado, el notebook entero (generación en CPU + Whisper `large-v3` en cuda) tardó unos 14 minutos. La corrida `ttslibre_20261203T143056Z` dio exactamente los mismos números que la 3060: WER 0,354 / 0,266 (arf) y 0,332 / 0,208 (arm), y los mismos valores por frase. O sea: activar la GPU no cambió los audios (TTSLibre corre en CPU con la misma semilla) y Whisper da lo mismo en las dos máquinas. Ya no hace falta la 3060: todo corre en Kaggle. Para esto `transcribir.py` relanza el proceso en Linux con `LD_LIBRARY_PATH` apuntando a cuBLAS y cuDNN de pip.


## TTSLibre: diagnóstico de la variante «partido» (2026-12-03)

Escucha de `ttslibre_20261203T125935Z`: en f20 `partido` hay silencios de 3 a 4 s entre pedazos (medidos: 3,6 s y unos 3 s, más 2,7 s al final; el archivo dura 19,75 s). Las pausas puestas por el código son de 0,15 a 0,3 s. Causa: con más tiempo, TTSLibre no habla más lento; habla rápido («charlndo») y rellena con silencio. El rango de velocidad se midió sobre clips que incluyen silencio, así que sobra tiempo en cada pedazo. f13 `partido` (1,4 s) suena «no ga-ga-gacias». Arreglo posible, sin hacer: recortar silencios por pedazo y medir la velocidad solo sobre el tramo con voz.

## Decisión: voz del personaje con Piper (2026-12-04)

TTSLibre queda en pausa: los errores de pronunciación son del modelo. La voz es para un personaje. Se eligió la hablante `arf_03397` de OpenSLR 61 (116 frases, unos 10 minutos, 48 kHz) escuchando muestras de las 28 hablantes con más de 100 frases. Se ajusta Piper (`piper1-gpl`) desde `es_MX/ald/medium`, con `espeak` `es-419` como Daniela. Todo fijo en `config/voz.json`; notebook `notebooks/ev-tts-piper-voz-kaggle.ipynb`; licencias en `LICENSES.md`.

Riesgo: 10 minutos de audio es poco; la guía de Piper cita voces de 0,9 a 4 horas. Hay que escuchar si sobreajusta o si suena inestable.

## Ajuste de Piper con `arf_03397` en Kaggle (2026-12-04)

Notebook en Kaggle: `matseddens/notebook2ab4c890d1` (privado), importado de `notebooks/ev-tts-piper-voz-kaggle.ipynb`.

### Prueba corta de 10 épocas (sesión interactiva, GPU T4)

Anduvo de punta a punta: instalación, dataset (116 frases), entrenamiento, exportación a ONNX, 60 tomas y Whisper `large-v3` en GPU. WER medio 0,621; 8 de 60 tomas sin diferencias y 43 con WER ≥ 0,3. Es lo esperable con 10 épocas: la prueba valida el proceso, no la voz. Unas 7 s por época (6 pasos con lote de 16).

Errores encontrados y corregidos en el camino:

- Con validación cada 50 épocas, una corrida de 10 no guardaba `last.ckpt` (Lightning solo lo guarda al validar). Ahora valida cada `min(50, épocas)` (`08d7bf0`).
- Con UTMOS desactivado, el checkpoint por `val_mos` cortaba el entrenamiento en la primera validación. `scripts/piper_fit.py` lo quita (`85dd77d`).
- Al volver a correr un notebook en la misma sesión fallaba el clon, porque el directorio actual había sido borrado. Ahora entra a `/kaggle/temp` antes (`42def4f`) y lo crea si falta (en una máquina nueva no existe).

### Corrida completa de 2.000 épocas (lanzada el 2026-12-04)

Lanzada como **Version 1** del notebook (Save & Run All, GPU T4), desde el commit `85dd77d`. A los 26 minutos ya había instalado todo y estaba bajando el ZIP de OpenSLR. Debería tardar unas 4 a 5 horas en total. Al terminar, el Output de la versión trae:

- `voz/es_AR-arf03397-medium.onnx` y `.onnx.json`: el modelo.
- `voz/es_AR-arf03397-medium.ckpt`: el checkpoint, para seguir entrenando.
- `voz/entreno.log` y `voz/dataset.json` (hashes de lo bajado).
- `piper_<fecha>/` y su ZIP: 60 tomas, `resultados.csv`, `entorno.json` y `transcripciones.csv`.

Si la versión falló o se cortó, mirar la pestaña Logs de la versión. Kaggle no conserva `/kaggle/temp` entre corridas: una versión nueva empieza de cero.

### Resultado de la corrida completa (revisado 2026-12-05)

**Version 1 terminó bien** (estado `COMPLETE`): llegó a la época 1999 de 2.000, exportó el ONNX y evaluó 60 tomas sin fallos. Última validación: `val_vocoder_mel` 0,345 (0,346–0,347 en las validaciones anteriores). El Output se bajó con `kaggle kernels output` a una carpeta local fuera del repo (`ev-tts-completo/salidas_kaggle/piper_arf03397_v1/` en el N100). **Todavía no se copió a Drive.**

| Archivo | Tamaño |
|---|---|
| `voz/es_AR-arf03397-medium.onnx` | 63.516.051 B |
| `voz/es_AR-arf03397-medium.ckpt` | 845.890.385 B |
| Corrida de evaluación `piper_20261205T004532Z` | 60 tomas en CPU, `piper-tts` 1.9.0 (no 1.8.0 como dice `engines.json`), memoria pico 458,9 MB |

**Whisper `large-v3` (20 frases x 3 tomas):** WER medio **0,105**; 36 de 60 tomas sin diferencias; 4 con WER ≥ 0,3. RTF mediano 0,07.

| Voz | WER medio | Sin diferencias | WER ≥ 0,3 |
|---|---|---|---|
| **Piper `arf_03397`, 2.000 épocas** | **0,105** | **36 de 60** | **4** |
| Misma voz, 10 épocas | 0,621 | 8 | 43 |
| TTSLibre `partido` (arf / arm) | 0,266 / 0,208 | — | 19 / 14 |
| TTSLibre `original` (arf / arm) | 0,354 / 0,332 | 21 / 26 | 19 / 17 |

Daniela nunca se transcribió: no entra en la comparación de WER.

- **Sin frases de prueba en el corpus:** según `line_index_female.tsv` (sha256 `b1ecaea9…7dc9e2`, el mismo de `dataset.json`), `arf_03397` tiene 116 frases y ninguna coincide con las 20 de prueba. Casi todas traen palabras que el corpus no tiene (por ejemplo «vos», «tenés», «decime», «WhatsApp», «charlando»). Los aciertos no salen de haber memorizado esas frases.
- **Bien en las 3 tomas:** f01, f03, f08, f10, f11, f14 (fecha y hora), f17, f18 y f20 (la larga, que en TTSLibre `original` era ininteligible).
- **Fallos repetidos:** f16 (nombres propios: «Ituzaingó» y «Chivilcoy» mal en las 3 tomas, la toma 1 ininteligible, WER 0,48); f06 («ayer medicó» → «a ser médico» en las 3); f09 («Llegaste» → «Quedaste» o «Teaste» en las 3); f02 («querés» → «crees» en las 3); f07 («parra» → «parada» o «parga» en las 3).
- **Dudosos por Whisper:** f12 «Dale.» → «¡Vale!» y f13 «No, gracias.» → «¡Nos gracias!», una toma cada una. f15: Whisper escribe «4079» en vez de dígitos sueltos; no prueba que se hayan leído mal.
- **Límite:** WER bajo no garantiza buena pronunciación ni buen timbre. Falta escuchar.

Pistas de escucha armadas en `piper_arf03397_v1/escucha/` (volumen igualado por pico): las 20 frases (toma 1), pares voz nueva → Daniela (f01, f03, f04, f05, f18, f20) y las 3 tomas de f02, f06, f09 y f16.

**Veredicto de escucha (2026-12-05):** «Daniela sigue sonando mejor». La voz `arf_03397` de 2.000 épocas no la supera, aunque mida bien en WER. No se detalló en qué aspecto (timbre, ritmo, naturalidad). Daniela sigue sin estar habilitada para uso comercial, así que el veredicto no resuelve la voz del personaje.

## Observación de escucha: timbre metálico (2026-12-01)

- Piper y Kokoro tienen una calidad metalizada, con vibraciones, que quien escuchó describe como propia de ambos y no de una frase o variante. La notó al comentar f16 de Kokoro.
- Referencia mencionada: Edge no tiene ese problema y suena plano, pero no tiene acento rioplatense ni capacidad de actuación.
- Es una apreciación a oído, no una comparación ciega. Causa sin verificar. En seis versiones de f16 de la corrida corregida no hubo muestras al tope: el recorte al guardar no lo explica.
- Evaluar el timbre aparte del acento, la estabilidad y la actuación.

## Sin verificar

- (Verificado el 2026-12-03 para TTSLibre en CPU: misma semilla, commit y versiones repiten el audio byte a byte. Para Piper y Kokoro sigue sin verificar.)

## Pendiente

- Alcance de la licencia de `lessac` sobre Daniela.
- Definir **antes de escuchar** cuántos fallos descalifican a un motor.
- Matriz de controles: ritmo, pausas, duración, F0, energía y fonemas. En el código de Piper 1.8.0 se ven un ritmo global (`length_scale`), dos parámetros de ruido, volumen y fonemas entre `[[ ]]`. Nada de eso está probado acá.
- Kokoro y TTSLibre.
- TTSLibre «partido»: recortar silencios por pedazo y medir la velocidad solo sobre el tramo con voz (opcional, TTSLibre está en pausa).
- Quizás una prueba rápida de una voz es-AR de Edge/Azure como referencia de timbre.
- Copiar `kokoro_20261201T183448Z` a la carpeta de Drive.

## Próximo paso

Hecho el 2026-12-05: la corrida terminó, se bajó el Output y se midió el WER (ver «Resultado de la corrida completa»).

Hecho el 2026-12-05: escucha. Veredicto: Daniela sigue sonando mejor (ver «Resultado de la corrida completa»).

1. **Decidir cómo seguir con la voz propia.** Sin decidir. Causa más probable: 10 minutos de audio, contra 0,9 a 4 horas en las voces que cita la guía de Piper (ver «Decisión: voz del personaje con Piper»). Opciones: juntar más audio de una hablante (o varias parecidas) de OpenSLR 61, o cambiar de motor.
2. Copiar el Output a la carpeta privada `EV-TTS` de Drive. Pesa unos 890 MB por el checkpoint; el conector no admite más de 10 MB, así que hay que usar Drive para escritorio.
3. Si se llega a una voz que sirva, el paso siguiente es la capa de expresividad independiente del motor (ritmo, pausas, `length_scale`, ruido) y probar `[[ fonemas ]]` en los nombres propios y palabras que fallaron (f16, f06, f09).

Pendiente de antes, sin urgencia: escuchar `rioplatense` de `kokoro_20261201T183448Z` contra `kokoro_20261201T164228Z` (f06, f14, f15, f16, f18, f20) y completar la escucha de las 60 tomas de Daniela.
