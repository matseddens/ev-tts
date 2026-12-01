# Estado del trabajo

Actualizado: 2026-12-01

## Para retomar

Traé los cambios, leé este archivo y seguí por «Próximo paso». Al cerrar un bloque, actualizalo y hacé commit y push.

## Hecho

- Estructura del repo, configuración fija de Piper, 20 frases, descarga verificada, evaluación y notebook de Kaggle.
- Revisión inicial de licencias de Piper y Daniela ([LICENSES.md](LICENSES.md)).
- Pruebas sin red, con un sintetizador falso.

## Sin verificar

- Ninguna corrida real: no se instaló `piper-tts` ni se descargó el modelo.
- El notebook no se ejecutó en Kaggle.
- Si `onnxruntime.set_seed` hace repetibles las tomas de Piper.

## Pendiente

- Alcance de la licencia de `lessac` sobre Daniela.
- Definir **antes de escuchar** cuántos fallos descalifican a un motor.
- Matriz de controles: ritmo, pausas, duración, F0, energía y fonemas. En el código de Piper 1.8.0 se ven un ritmo global (`length_scale`), dos parámetros de ruido, volumen y fonemas entre `[[ ]]`. Nada de eso está probado acá.
- Kokoro y TTSLibre.

## Próximo paso

Importar el notebook en Kaggle y generar con Daniela en CPU desde una sesión nueva. El paso termina cuando salen las 60 tomas y el ZIP.
