"""Crea un acceso directo 'MixingChat' con su ícono en el Escritorio (Windows).

Usa dist\\MixingChat.exe si existe; si no, abre MixingChat.pyw con pythonw.
"""

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def ps_quote(value: str) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def main():
    exe = ROOT / "dist" / "MixingChat.exe"
    if exe.exists():
        target, args = exe, ""
    else:
        pyw = shutil.which("pythonw") or str(Path(sys.executable).with_name("pythonw.exe"))
        target, args = Path(pyw), f'"{ROOT / "MixingChat.pyw"}"'
    icon = ROOT / "mixingchat" / "assets" / "icon.ico"
    script = (
        "$d=[Environment]::GetFolderPath('Desktop');"
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $d 'MixingChat.lnk'));"
        f"$s.TargetPath={ps_quote(target)};"
        f"$s.Arguments={ps_quote(args)};"
        f"$s.WorkingDirectory={ps_quote(ROOT)};"
        f"$s.IconLocation={ps_quote(icon)};"
        "$s.Description='Balance Juego / Chat de voz';"
        "$s.Save()"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True)
    print("Acceso directo 'MixingChat' creado en el Escritorio.")


if __name__ == "__main__":
    main()
