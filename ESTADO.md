# Estado del trabajo

Actualizado: 2026-12-01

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

### Corrección posterior a esa corrida (sin ejecutar en Kaggle)

- misaki escribe algunos diptongos con letras pensadas para el inglés (por ejemplo, «ei» como `A` y «ai» como `I`), también en español. El modelo las acepta sin aviso. Afectaban a f14, f16 y f18, entre otras. La variante `rioplatense` ahora las expande y reemplaza `ɪ ʊ` por `i u`.
- «1.250» se transcribía como «uno» seguido de «doscientos cincuenta». La variante `rioplatense` ahora pasa las cifras a palabras antes de generar fonemas. Sin concordancia con el sustantivo.
- Respecto de la corrida guardada, deberían cambiar los fonemas de `rioplatense` en f06, f14, f15, f16, f18 y f20. `original` no cambia.
- No está demostrado que esto explique el acento raro: la entonación y las voces pueden influir.
- El ZIP está en la carpeta `EV-TTS` de Drive. El conector de Drive no admite archivos de más de 10 MB; se copió con Drive para escritorio.

## Sin verificar

- Si la misma semilla repite el mismo audio. Que difieran entre semillas distintas no lo demuestra.

## Pendiente

- Alcance de la licencia de `lessac` sobre Daniela.
- Definir **antes de escuchar** cuántos fallos descalifican a un motor.
- Matriz de controles: ritmo, pausas, duración, F0, energía y fonemas. En el código de Piper 1.8.0 se ven un ritmo global (`length_scale`), dos parámetros de ruido, volumen y fonemas entre `[[ ]]`. Nada de eso está probado acá.
- Kokoro y TTSLibre.

## Próximo paso

Repetir la corrida de Kokoro en Kaggle con la corrección y comparar `rioplatense` nueva contra la guardada en f06, f14, f15, f16, f18 y f20. Después, elegir una voz para hacer 3 tomas por frase. Para Piper: definir el criterio de descarte y después escuchar las 60 tomas, completando `resultados.csv`. Las 60 tomas y la planilla están en el ZIP guardado en Drive; no hace falta volver a ejecutar el notebook.
