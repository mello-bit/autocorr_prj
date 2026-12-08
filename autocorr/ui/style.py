"""Крупные шрифты и кнопки, общие настройки внешнего вида."""
import sys
import tkinter.font as tkfont
from tkinter import ttk

import matplotlib

from .fonts import DEFAULT_FAMILY, font_paths


BASE_SIZE = 14
DEFAULT_LW = 2.2

_fonts = []   # ссылки на шрифты, чтобы их не удалил сборщик мусора
_bold = None
_mpl_loaded = False


def apply_style(root):
    _load_matplotlib_files()
    _theme(root)
    set_ui_font(root, DEFAULT_FAMILY)


def set_ui_font(root, family):
    """Поставить семейство на виджеты Tk и на подписи графиков."""
    global _bold
    family = _known_family(root, family)
    _load_matplotlib_files()
    matplotlib.rcParams["font.family"] = [family, "DejaVu Sans"]
    matplotlib.rcParams["font.size"] = 14
    matplotlib.rcParams["axes.titlesize"] = 15
    matplotlib.rcParams["axes.labelsize"] = 14

    for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont", "TkFixedFont"):

        try:
            tkfont.nametofont(name).configure(family=family, size=BASE_SIZE)
        except Exception:
            pass

    root.option_add("*TCombobox*Listbox.font", tkfont.nametofont("TkDefaultFont"))
    root.option_add("*Text.font", tkfont.nametofont("TkDefaultFont"))

    if _bold is None:
        _bold = tkfont.Font(root=root, family=family, size=BASE_SIZE + 3, weight="bold")
        _fonts.append(_bold)
    else:
        _bold.configure(family=family, size=BASE_SIZE + 3, weight="bold")

    st = ttk.Style(root)
    st.configure("Big.TButton", padding=(16, 8), font=_bold)


def _theme(root):
    st = ttk.Style(root)

    if sys.platform.startswith("linux") and "clam" in st.theme_names():
        st.theme_use("clam")

    st.configure("TButton", padding=(10, 6))
    st.configure("TCheckbutton", padding=(2, 3))
    st.configure("TRadiobutton", padding=(2, 3))
    st.configure("TNotebook.Tab", padding=(14, 6))
    st.configure("Small.TButton", padding=(8, 4))
    st.configure("Hint.TLabel", foreground="#555555")
    st.configure("Info.TLabel", foreground="#0b5394")


def _known_family(root, family):
    have = set(tkfont.families(root))

    if family in have:

        return family

    return tkfont.nametofont("TkDefaultFont").actual("family")


def _load_matplotlib_files():
    global _mpl_loaded

    if _mpl_loaded:

        return

    _mpl_loaded = True
    from matplotlib import font_manager

    for path in font_paths():
        font_manager.fontManager.addfont(str(path))
