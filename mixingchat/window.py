"""Integración con Windows: ícono propio y barra de título moderna.

- Ícono de la app en la barra de título, la barra de tareas y Alt+Tab
  (en vez de la pluma de Tk o el logo de Python).
- Barra de título oscura con los colores de la app usando DWM, la API
  nativa de Windows: se conservan el ajuste a los bordes (Snap), las
  animaciones y los botones de minimizar/cerrar del sistema.
    * Windows 11: color de fondo, texto y borde personalizados.
    * Windows 10 (1809+): modo oscuro.
"""

from __future__ import annotations

import sys
from pathlib import Path

APP_ID = "MixingChat.JuegoChat.1"


def asset_path(name: str) -> Path:
    """Ruta a un recurso, también dentro del .exe de PyInstaller."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    packaged = base / "mixingchat" / "assets" / name
    if packaged.exists():
        return packaged
    return Path(__file__).resolve().parent / "assets" / name


def set_app_id() -> None:
    """Hace que Windows agrupe la ventana como 'MixingChat' y no como Python.

    Debe llamarse antes de crear la ventana para que la barra de tareas use
    nuestro ícono.
    """
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except Exception:
        pass


def apply_icon(root) -> None:
    """Pone el ícono en la ventana principal y en todas las que se abran."""
    import tkinter as tk

    try:
        png = tk.PhotoImage(file=str(asset_path("icon.png")))
        small = tk.PhotoImage(file=str(asset_path("icon_64.png")))
        root.iconphoto(True, png, small)
        root._mixingchat_icons = (png, small)  # evitar que el GC las borre
    except Exception:
        pass
    if sys.platform == "win32":
        ico = asset_path("icon.ico")
        if ico.exists():
            try:
                root.iconbitmap(default=str(ico))
            except Exception:
                pass


_HICONS: list = []  # mantener vivos los íconos nativos


def _toplevel_hwnd(root):
    import ctypes

    root.update_idletasks()
    return ctypes.windll.user32.GetParent(root.winfo_id()) or root.winfo_id()


def apply_native_icon(root) -> bool:
    """Pone el .ico directamente con la API de Windows (WM_SETICON).

    Es lo que usan la barra de título, la barra de tareas y Alt+Tab; más
    confiable que el ícono de Tk. Se usa el tamaño exacto que pide el
    sistema según el escalado de pantalla.
    """
    if sys.platform != "win32":
        return False
    ico = asset_path("icon.ico")
    if not ico.exists():
        return False
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        user32.LoadImageW.restype = wintypes.HANDLE
        user32.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
                                      ctypes.c_int, ctypes.c_int, wintypes.UINT]
        user32.SendMessageW.restype = ctypes.c_ssize_t
        user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t]
        IMAGE_ICON, LR_LOADFROMFILE, WM_SETICON = 1, 0x10, 0x0080
        SM_CXICON, SM_CXSMICON = 11, 49

        hwnd = _toplevel_hwnd(root)
        big_px = max(32, user32.GetSystemMetrics(SM_CXICON))
        small_px = max(16, user32.GetSystemMetrics(SM_CXSMICON))
        big = user32.LoadImageW(None, str(ico), IMAGE_ICON, big_px, big_px, LR_LOADFROMFILE)
        small = user32.LoadImageW(None, str(ico), IMAGE_ICON, small_px, small_px, LR_LOADFROMFILE)
        if not big or not small:
            return False
        _HICONS.extend([big, small])
        user32.SendMessageW(hwnd, WM_SETICON, 1, big)    # ICON_BIG: barra de tareas / Alt+Tab
        user32.SendMessageW(hwnd, WM_SETICON, 0, small)  # ICON_SMALL: barra de título
        return True
    except Exception:
        return False


def _colorref(hex_color: str) -> int:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return r | (g << 8) | (b << 16)  # COLORREF = 0x00BBGGRR


def style_titlebar(root, caption: str, text: str, border: str) -> bool:
    """Barra de título oscura/personalizada. Devuelve True si se aplicó."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        from ctypes import wintypes

        hwnd = _toplevel_hwnd(root)
        dwm = ctypes.windll.dwmapi
        dwm.DwmSetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD,
                                              ctypes.c_void_p, wintypes.DWORD]

        def set_attr(attr: int, value: int) -> bool:
            v = ctypes.c_int(value)
            return dwm.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(v), ctypes.sizeof(v)) == 0

        # Modo oscuro (20 en Win10 20H1+/Win11, 19 en Win10 1809-1909).
        ok = set_attr(20, 1) or set_attr(19, 1)
        # Colores personalizados (sólo Windows 11; en Win10 se ignoran).
        set_attr(35, _colorref(caption))  # DWMWA_CAPTION_COLOR
        set_attr(36, _colorref(text))     # DWMWA_TEXT_COLOR
        set_attr(34, _colorref(border))   # DWMWA_BORDER_COLOR
        set_attr(33, 2)                   # DWMWA_WINDOW_CORNER_PREFERENCE = redondeadas

        # Forzar a Windows a repintar el marco con los nuevos colores.
        SWP = 0x0001 | 0x0002 | 0x0004 | 0x0020  # NOSIZE|NOMOVE|NOZORDER|FRAMECHANGED
        ctypes.windll.user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, SWP)
        return ok
    except Exception:
        return False
