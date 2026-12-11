# MixingChat — balance Juego ⇄ Chat de voz

App de escritorio para **Windows** que reparte el volumen entre el **juego** y el
**chat de voz** (Discord, TeamSpeak, etc.) usando los **dos botones laterales**
del mouse. Pensada para un **Razer Mamba Wireless** + **Sony INZONE H6 Air**,
pero funciona con cualquier mouse con botones 4/5 y cualquier audífono.

![captura](docs/captura.png)

Son **7 posiciones** (3 por lado + centro); se puede subir a 9 u 11.

| Posición       | Juego | Chat |
|----------------|:-----:|:----:|
| **FULL CHAT**  | 0 %*  | 100 %|
| chat 2/3       | 33 %  | 100 %|
| chat 1/3       | 67 %  | 100 %|
| **CENTRO**     | 100 % | 100 %|
| juego 1/3      | 100 % | 67 % |
| juego 2/3      | 100 % | 33 % |
| **FULL JUEGO** | 100 % | 0 %* |

\* Configurable: "Volumen mínimo en el extremo" (p. ej. 15 % para no perder del todo el otro lado).

- Botón lateral **delantero** → mueve hacia **Juego**.
- Botón lateral **trasero** → mueve hacia **Chat**.
- Cada toque avanza una posición; de extremo a extremo son 6 toques.
- Se puede invertir los botones y mostrar un aviso en pantalla al cambiar.

### Aviso sonoro (para pantalla completa)

Cada cambio suena con un tono distinto, así sabes dónde quedaste sin mirar:

| Posición      | Sonido                                   |
|---------------|------------------------------------------|
| FULL CHAT     | doble pitido **grave** (~425 Hz)         |
| hacia el chat | pitido simple, más grave cuanto más chat |
| **CENTRO**    | **"ding-ding" de campana** (acorde con eco): centrado perfecto |
| hacia el juego| pitido simple, más agudo cuanto más juego|
| FULL JUEGO    | doble pitido **agudo** (~850 Hz)         |

Se activa/desactiva y se ajusta su volumen en **Controles → Otros** (botón *Probar*
para escuchar chat → centro → juego). El pitido nunca se ve afectado por el balance:
MixingChat excluye su propio audio.

Para evitar chasquidos: el volumen cambia en una rampa suave (~0,16 s), los avisos
nunca se cortan entre sí y se reproducen por una salida de audio que queda
abierta (así el driver no hace "pop" al abrir/cerrar en cada pitido).

## Cómo funciona

Windows le da a cada app su propio volumen (lo que ves en *Mezclador de volumen*).
MixingChat clasifica cada app que suena como **Juego**, **Chat** o **Ignorada** y
ajusta su volumen. Por eso no depende del audífono: el INZONE H6 Air no tiene
dial ChatMix por hardware, y esto lo resuelve por software.

- Chat: Discord, TeamSpeak, Mumble, Teams, Zoom, WhatsApp, Telegram… (editable).
- Juego: por defecto, **todo lo que no sea chat ni ignorado** (así no tienes que agregar cada juego).
- Ignoradas: Spotify (para que la música no cambie). En la pestaña **Apps** puedes marcar cualquier app.
- El nivel escala el volumen que la app ya tenía (si Discord estaba al 70 %, el centro lo deja en 70 %).
- Al salir, se restauran los volúmenes originales.

## Ícono y ventana

La app tiene ícono propio (dial chat/juego) en la ventana, la barra de tareas, la
bandeja y el `.exe`. La barra de título usa el modo oscuro nativo de Windows: en
Windows 11 toma los mismos colores de la app; en Windows 10 queda oscura.
El ícono se regenera con `python tools/make_icon.py`.

## Instalación

1. Instala **Python 3.10+** desde <https://www.python.org/downloads/> (marca *Add Python to PATH*).
2. Doble clic en **`instalar.bat`**.
3. Doble clic en **`iniciar.bat`**.

Queda en la bandeja del sistema (junto al reloj); cerrar la ventana la oculta, "Salir" desde el ícono la cierra.
Sólo corre una copia a la vez: si la abres de nuevo, aparece la ventana de la que ya está corriendo.

Opcional: **`compilar_exe.bat`** genera `dist\MixingChat.exe` (con su ícono) para no depender de Python.
**`crear_acceso_directo.bat`** pone un acceso directo con el ícono en el Escritorio
(al `.exe` si ya lo compilaste; si no, a la versión con Python).
Para que arranque con Windows, pon un acceso directo al `.exe` (o a `iniciar.bat`) en
`Win + R` → `shell:startup`.

## Configurar los botones del Razer Mamba

**Opción A — sin tocar Synapse (más simple):** los botones laterales vienen como
*Botón 4 / Botón 5* (Atrás / Adelante). MixingChat los escucha directamente.
Si no quieres que además hagan "Atrás" en el navegador, activa
*Controles → Bloquear su función original*.

**Opción B — con Razer Synapse (recomendado si un juego usa los botones 4/5):**
1. Synapse → Mamba Wireless → *Personalizar*.
2. Botón lateral trasero → *Función de teclado* → **F13**.
3. Botón lateral delantero → *Función de teclado* → **F14**.
4. (Opcional) cualquier otro botón → **F15** para ir directo al **Centro**.

F13–F15 no existen en el teclado, así que no chocan con nada en los juegos.
Las teclas se cambian en la pestaña **Controles**.

## Notas

- Si el juego tiene **chat de voz integrado** (Valorant, CS2, Fortnite…), ese audio
  sale del mismo proceso que el juego y Windows no permite separarlo; el balance
  funciona con chats externos (Discord, etc.).
- Controla las apps del **dispositivo de salida predeterminado** de Windows: deja
  los INZONE como predeterminados.
- Si un juego corre **como administrador**, ejecuta MixingChat también como
  administrador para que el mouse se detecte dentro del juego.
- El aviso **visual** no aparece sobre juegos en *pantalla completa exclusiva*
  (usa *ventana sin bordes* si lo quieres ver); el aviso **sonoro** sí funciona siempre.

## Desarrollo

```bash
python -m unittest discover -s tests -t .
python -m mixingchat
```

Fuera de Windows arranca en *modo demo* (apps simuladas) para trabajar la interfaz.
