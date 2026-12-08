"""Файлы трёх семейств и регистрация их до старта Tk и matplotlib."""

import os
import sys
import tempfile
from pathlib import Path


FAMILIES = ("BBH Bogle", "Agrave Pro", "Shantell Sans")
DEFAULT_FAMILY = "Shantell Sans"
CYRILLIC_FAMILIES = frozenset({DEFAULT_FAMILY})

_ready = False


def font_dir():

    if getattr(sys, "frozen", False):

        return Path(getattr(sys, "_MEIPASS")) / "autocorr" / "ui" / "fonts"

    return Path(__file__).resolve().parent


def font_paths():

    return sorted(p for p in font_dir().glob("*.ttf") if p.is_file())


def register_fonts():
    """Сделать файлы видимыми системному поиску шрифтов. Повторный вызов ничего не делает."""
    global _ready

    if _ready:

        return

    _ready = True
    directory = font_dir()

    if not any(directory.glob("*.ttf")):

        return

    if sys.platform.startswith("win"):
        _register_windows(directory)

        return

    if sys.platform.startswith("linux"):
        _register_fontconfig(directory)


def _register_fontconfig(directory):
    conf_dir = Path(tempfile.mkdtemp(prefix="autocorr-fontconfig-"))
    cache = conf_dir / "cache"
    cache.mkdir()
    folder = _xml(directory.as_posix())
    cache_xml = _xml(cache.as_posix())
    conf = (
        '<?xml version="1.0"?>\n'
        '<!DOCTYPE fontconfig SYSTEM "fonts.dtd">\n'
        "<fontconfig>\n"
        '  <include ignore_missing="yes">/etc/fonts/fonts.conf</include>\n'
        f"  <dir>{folder}</dir>\n"
        f"  <cachedir>{cache_xml}</cachedir>\n"
        "</fontconfig>\n"
    )
    path = conf_dir / "fonts.conf"
    path.write_text(conf, encoding="utf-8")
    os.environ["FONTCONFIG_FILE"] = str(path)


def _register_windows(directory):
    import ctypes

    private = 0x10
    gdi = ctypes.windll.gdi32

    for file in directory.glob("*.ttf"):
        gdi.AddFontResourceExW(str(file), private, 0)


def _xml(text):

    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
