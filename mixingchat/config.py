"""Configuración persistente (JSON en %APPDATA%/MixingChat/config.json)."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path

DEFAULT_CONFIG: dict = {
    # Resolución: 1 paso por lado = 3 posiciones (Chat / Centro / Juego).
    "steps_per_side": 1,
    # Volumen al que baja el lado "perdedor" en el extremo (0.0 = silencio).
    "min_volume": 0.0,
    "position": 0,
    "remember_position": True,
    # Botones laterales del Razer Mamba: x1 = trasero (Back), x2 = delantero (Forward).
    "mouse_enabled": True,
    "mouse_button_game": "x2",
    "mouse_button_chat": "x1",
    # Evita que los botones hagan "Atrás/Adelante" en navegador/Explorer.
    "block_mouse_buttons": False,
    # Teclas alternativas (útil si en Razer Synapse asignas los botones a F13/F14).
    "keys_enabled": True,
    "key_game": "f14",
    "key_chat": "f13",
    "key_center": "f15",
    # Clasificación de apps (nombres de proceso, sin distinguir mayúsculas).
    "chat_apps": [
        "Discord.exe",
        "DiscordPTB.exe",
        "DiscordCanary.exe",
        "TeamSpeak.exe",
        "ts3client_win64.exe",
        "mumble.exe",
        "ms-teams.exe",
        "Teams.exe",
        "Zoom.exe",
        "WhatsApp.exe",
        "Telegram.exe",
        "Guilded.exe",
        "Skype.exe",
    ],
    # "auto": todo lo que no sea chat ni ignorado se trata como juego.
    # "list": sólo los procesos de game_apps se tratan como juego.
    "game_mode": "auto",
    "game_apps": [],
    "ignored_apps": [
        "Spotify.exe",
        "MixingChat.exe",
        "pythonw.exe",
    ],
    "show_osd": True,
    # Aviso sonoro al moverse (se oye aunque el juego esté en pantalla completa).
    "sound_feedback": True,
    "sound_volume": 0.35,
    "osd_seconds": 1.2,
    "start_minimized": False,
}


def config_path() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home() / ".config")
    return Path(base) / "MixingChat" / "config.json"


def load_config() -> dict:
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    path = config_path()
    try:
        with open(path, "r", encoding="utf-8") as fh:
            stored = json.load(fh)
        if isinstance(stored, dict):
            cfg.update({k: v for k, v in stored.items() if k in DEFAULT_CONFIG})
    except FileNotFoundError:
        pass
    except (OSError, ValueError):
        # Config corrupta: se usan los valores por defecto.
        pass
    return cfg


def save_config(cfg: dict) -> None:
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, indent=2, ensure_ascii=False)
    os.replace(tmp, path)
