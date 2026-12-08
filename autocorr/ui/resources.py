"""Пути к ресурсам рядом с пакетом, в том числе в сборке PyInstaller."""

from pathlib import Path


RESOURCE_DIR = Path(__file__).resolve().parents[1] / "resources"
