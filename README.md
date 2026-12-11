<p align="center">
  <img src="docs/icono.png" width="96" alt="Ícono de MixingChat">
</p>

<h1 align="center">MixingChat</h1>

<p align="center">
  <b>Balancea el volumen entre tu juego y tu chat de voz con los botones laterales del mouse.</b><br>
  Para Windows · funciona con cualquier mouse con botones laterales, cualquier audífono y cualquier app de chat.
</p>

![MixingChat: ventana principal y aviso en pantalla](docs/captura.png)

## ¿Qué es?

Cuando juegas con amigos, el juego y el chat de voz compiten por tus oídos: en
una partida tensa quieres escuchar los pasos, y en el lobby quieres escuchar a
tu equipo. Algunos audífonos traen una perilla de mezcla juego/chat; la mayoría
no.

**MixingChat agrega esa perilla por software.** Con un botón lateral del mouse
subes el juego (y bajas el chat); con el otro, al revés. Todo sin salir del
juego, sin abrir el mezclador de Windows y sin tocar el volumen general.

- 🎮 **Funciona dentro del juego**, también en pantalla completa.
- 🖱️ **Usa los botones laterales** que casi nadie ocupa (Botón 4 / Botón 5),
  o cualquier tecla o botón que asignes desde el software de tu mouse.
- 🎧 **Independiente del audífono**: no necesita drivers ni hardware especial.
- 💬 **Reconoce las apps de chat** más usadas (Discord, TeamSpeak, Mumble,
  Teams, Zoom, WhatsApp, Telegram…) y trata todo lo demás como juego.
- 🔔 **Te avisa dónde quedaste**, con un aviso en pantalla y con sonidos
  distintos para cada posición, para saberlo sin mirar.
- 🪶 **Liviana y discreta**: vive en la bandeja del sistema, se abre una sola
  vez y deja todo como estaba al salir.

> Nació para un Razer Mamba Wireless y unos Sony INZONE H6 Air (audífonos sin
> perilla de mezcla), pero no depende de ninguna marca.

## Cómo se usa

La mezcla tiene **7 posiciones** (3 hacia cada lado + centro); en la
configuración se puede subir a 9 u 11.

| Posición       | Juego | Chat  |
|----------------|:-----:|:-----:|
| **FULL CHAT**  | 0 %\* | 100 % |
| chat 2/3       | 33 %  | 100 % |
| chat 1/3       | 67 %  | 100 % |
| **CENTRO**     | 100 % | 100 % |
| juego 1/3      | 100 % | 67 %  |
| juego 2/3      | 100 % | 33 %  |
| **FULL JUEGO** | 100 % | 0 %\* |

\* Configurable con *Volumen mínimo en el extremo* (por ejemplo 15 %, para no
perder del todo el otro lado).

- **Botón lateral delantero** → un paso hacia el **juego**.
- **Botón lateral trasero** → un paso hacia el **chat**.
- De un extremo al otro son 6 toques. También puedes hacer clic en la barra,
  usar los botones de la ventana o el menú del ícono de la bandeja.
- Los botones se pueden invertir, y hay una tecla opcional para volver directo
  al **centro**.

Los porcentajes se aplican sobre el volumen que cada app ya tenía: si Discord
estaba al 70 %, en el centro sigue al 70 %.

### Avisos: en pantalla y con sonido

<img src="docs/aviso.png" width="340" align="right" alt="Aviso en pantalla en tres posiciones">

Cada vez que cambias de posición aparece un aviso en la parte inferior de la
pantalla, con el volumen de cada lado y la posición en la barra. Se desvanece
solo.

Como ese aviso no se ve sobre juegos en *pantalla completa exclusiva*, también
hay un **aviso sonoro**:

| Posición       | Sonido                                        |
|----------------|-----------------------------------------------|
| FULL CHAT      | doble pitido grave                            |
| hacia el chat  | pitido, más grave cuanto más chat             |
| **CENTRO**     | **"ding-ding" de campana**: centrado perfecto |
| hacia el juego | pitido, más agudo cuanto más juego            |
| FULL JUEGO     | doble pitido agudo                            |

Los sonidos son suaves y están pensados para audífonos: sin chasquidos, sin
cortarse entre sí, y nunca quedan silenciados por la propia mezcla.

<br clear="right">

## Pantallas

| Apps | Controles |
|:----:|:---------:|
| ![Pestaña Apps](docs/apps.png) | ![Pestaña Controles](docs/controles.png) |
| Las apps que están sonando y cómo se tratan. Selecciona una y márcala como **juego**, **chat** o **ignorada** (por ejemplo, para que tu música no cambie). | Botones del mouse, teclas, número de posiciones, volumen mínimo, avisos y arranque. Todo se guarda solo. |

## Instalación

### Opción A: ejecutable (recomendada)

1. Instala **Python 3.10 o superior** desde <https://www.python.org/downloads/>
   (marca *Add Python to PATH*). Sólo hace falta para compilar.
2. Doble clic en **`instalar.bat`** y luego en **`compilar_exe.bat`**.
3. Listo: `dist\MixingChat.exe`. Puedes copiarlo donde quieras.
4. Opcional: **`crear_acceso_directo.bat`** pone un acceso directo con ícono en
   el Escritorio.

### Opción B: con Python

1. Instala Python como en el paso 1.
2. Doble clic en **`instalar.bat`**.
3. Doble clic en **`iniciar.bat`** para abrir la app.

### Para que arranque con Windows

`Win + R` → `shell:startup` → copia ahí el acceso directo. Activa *Iniciar
minimizado* en **Controles** para que arranque directo en la bandeja.

La app queda en la **bandeja del sistema** (junto al reloj). Cerrar la ventana
sólo la oculta; para salir: clic derecho en el ícono → **Salir**. Si la abres de
nuevo mientras corre, aparece la ventana existente (nunca hay dos copias).

## Configurar los botones del mouse

**Sin software del fabricante (lo más simple).** Los botones laterales suelen
venir como *Botón 4 / Botón 5* (Atrás / Adelante), y MixingChat los escucha
directamente. Si no quieres que además hagan "Atrás" en el navegador, activa
**Controles → Bloquear su función original**.

**Con el software del mouse (recomendado si un juego ya usa esos botones).**
Asigna los botones a teclas que no existen en el teclado, así no chocan con
nada:

| Botón              | Tecla   | Acción          |
|--------------------|---------|-----------------|
| Lateral trasero    | **F13** | hacia el chat   |
| Lateral delantero  | **F14** | hacia el juego  |
| Otro (opcional)    | **F15** | volver al centro|

Ejemplo con **Razer Synapse**: dispositivo → *Personalizar* → botón lateral →
*Función de teclado* → F13 / F14. En Logitech G HUB, SteelSeries GG, Corsair
iCUE y similares es equivalente. Las teclas se pueden cambiar en
**Controles**.

## Cómo funciona

Windows le da a cada app su propio volumen (lo que ves en el *Mezclador de
volumen*). MixingChat revisa qué apps están sonando, clasifica cada una como
**juego**, **chat** o **ignorada**, y ajusta su volumen según la posición:

- **Chat**: la lista de apps de chat conocidas (editable).
- **Juego**: por defecto, *todo lo que no sea chat ni ignorado*, así no tienes
  que registrar cada juego. Si prefieres, puedes limitarlo a las apps que
  marques como juego.
- **Ignoradas**: no se tocan (por defecto, Spotify).

Los cambios de volumen se hacen en una rampa suave para no generar clics en
el audio. Las apps que abres después (un juego nuevo, una llamada) se ajustan
solas, y al salir de MixingChat cada app vuelve a su volumen original.

## Preguntas frecuentes

**¿Funciona con el chat de voz integrado del juego (Valorant, CS2, Fortnite…)?**
No. Ese audio sale del mismo programa que el juego y Windows no permite
separarlo. Funciona con chats externos como Discord.

**Los botones no responden dentro de un juego.**
Algunos juegos corren como administrador y bloquean a los programas que no lo
son. Abre MixingChat también como administrador.

**No veo el aviso en pantalla mientras juego.**
Los juegos en *pantalla completa exclusiva* tapan cualquier ventana. Usa el
modo *ventana sin bordes* o guíate por el aviso sonoro.

**Algunas apps no cambian de volumen.**
MixingChat controla el **dispositivo de salida predeterminado** de Windows.
Asegúrate de que tus audífonos lo sean.

**Windows sigue mostrando un ícono viejo.**
Windows guarda los íconos en caché. Ejecuta `ie4uinit.exe -show` o reinicia el
Explorador.

## Desarrollo

```
mixingchat/
  app.py              interfaz (tkinter), aviso en pantalla, bandeja
  balance.py          lógica de posiciones y niveles (sin dependencias)
  audio.py            volumen por app con Core Audio (pycaw)
  inputs.py           botones del mouse y teclas globales (pynput)
  sounds.py           generación y reproducción de los avisos sonoros
  window.py           ícono y barra de título nativos de Windows
  single_instance.py  una sola copia de la app
  config.py           configuración en %APPDATA%\MixingChat\config.json
tools/
  make_icon.py        genera mixingchat/assets/icon.*
  crear_acceso_directo.py
tests/                pruebas unitarias
```

```bash
python -m unittest discover -s tests -t .
python -m mixingchat
```

Fuera de Windows la app arranca en **modo demo** (con apps simuladas), útil
para trabajar en la interfaz.
