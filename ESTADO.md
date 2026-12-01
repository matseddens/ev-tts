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

## Sin verificar

- Si la misma semilla repite el mismo audio. Que difieran entre semillas distintas no lo demuestra.

## Pendiente

- Alcance de la licencia de `lessac` sobre Daniela.
- Definir **antes de escuchar** cuántos fallos descalifican a un motor.
- Matriz de controles: ritmo, pausas, duración, F0, energía y fonemas. En el código de Piper 1.8.0 se ven un ritmo global (`length_scale`), dos parámetros de ruido, volumen y fonemas entre `[[ ]]`. Nada de eso está probado acá.
- Kokoro y TTSLibre.

## Próximo paso

Definir el criterio de descarte y después escuchar las 60 tomas, completando `resultados.csv`. Las 60 tomas y la planilla están en el ZIP guardado en Drive; no hace falta volver a ejecutar el notebook.
