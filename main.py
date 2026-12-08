#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Точка входа. Запуск: python main.py   (сборка в exe: см. README.md)."""
from autocorr.ui.fonts import register_fonts

register_fonts()

import matplotlib  # noqa: E402

matplotlib.use("TkAgg")

from autocorr.ui.app import main  # noqa: E402

if __name__ == "__main__":
    main()
