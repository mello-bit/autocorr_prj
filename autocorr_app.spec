# -*- mode: python ; coding: utf-8 -*-
# Сборка:  pyinstaller autocorr_app.spec     (результат: dist/AutocorrApp[.exe])
# Шрифты лежат в пакете и распаковываются рядом с ним в сборке onefile.
a = Analysis(
    ["main.py"],
    pathex=["."],
    binaries=[],
    datas=[("autocorr/ui/fonts", "autocorr/ui/fonts"),
           ("autocorr/resources", "autocorr/resources")],
    hiddenimports=["matplotlib.backends.backend_tkagg", "PIL._tkinter_finder"],
    excludes=["scipy", "pandas", "PyQt5", "PyQt6", "PySide2", "PySide6", "IPython", "notebook", "pytest",
              "matplotlib.backends.backend_qt5agg", "matplotlib.backends.backend_qtagg",
              "matplotlib.backends.backend_gtk3agg", "matplotlib.backends.backend_wxagg"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [],
    name="AutocorrApp",
    console=False,          # без чёрного окна консоли
    upx=False,
    # icon="icon.ico",      # при желании добавить иконку
)
