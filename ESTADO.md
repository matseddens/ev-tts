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

Solo lectura de metadatos y código. **No se instaló ni se ejecutó.**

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

## Sin verificar

- Si la misma semilla repite el mismo audio. Que difieran entre semillas distintas no lo demuestra.

## Pendiente

- Alcance de la licencia de `lessac` sobre Daniela.
- Definir **antes de escuchar** cuántos fallos descalifican a un motor.
- Matriz de controles: ritmo, pausas, duración, F0, energía y fonemas. En el código de Piper 1.8.0 se ven un ritmo global (`length_scale`), dos parámetros de ruido, volumen y fonemas entre `[[ ]]`. Nada de eso está probado acá.
- Kokoro y TTSLibre.

## Próximo paso

Correr `notebooks/ev-tts-kokoro-kaggle.ipynb` en Kaggle. Para Piper: definir el criterio de descarte y después escuchar las 60 tomas, completando `resultados.csv`. Las 60 tomas y la planilla están en el ZIP guardado en Drive; no hace falta volver a ejecutar el notebook.
