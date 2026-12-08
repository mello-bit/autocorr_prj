"""Переменные Tk с настройками (общие для панели управления и графиков)."""
import tkinter as tk

from ..processes import PROCESSES
from .fonts import DEFAULT_FAMILY
from .style import DEFAULT_LW


DEFAULT_PROCESS = next(p.name for p in PROCESSES if p.name.startswith("Скачки: телеграфный"))


class Options:
    def __init__(self):
        self.process = tk.StringVar(value=DEFAULT_PROCESS)
        self.n = tk.IntVar(value=4000)
        self.maxlag = tk.IntVar(value=300)
        self.center = tk.BooleanVar(value=True)
        self.norm = tk.BooleanVar(value=False)
        self.cyclic = tk.BooleanVar(value=True)
        self.theory = tk.BooleanVar(value=True)
        self.loop = tk.BooleanVar(value=True)
        self.stepwise = tk.BooleanVar(value=False)
        self.hold = tk.DoubleVar(value=0.0)
        self.step = tk.IntVar(value=5)
        self.speed = tk.IntVar(value=20)
        self.mouse = tk.StringVar(value="pan")        # pan / zoom / draw
        self.snap = tk.BooleanVar(value=True)
        self.lw = tk.DoubleVar(value=DEFAULT_LW)
        self.font = tk.StringVar(value=DEFAULT_FAMILY)
        # значения параметров по процессам: {имя процесса: {ключ: StringVar}}
        self.params = {}

    def param_vars(self, proc):
        d = self.params.get(proc.name)
        if d is None:
            d = {q.key: tk.StringVar(value=f"{q.default:g}") for q in proc.params}
            self.params[proc.name] = d
        return d


def geti(var, default, lo, hi):
    try:
        return int(min(max(int(var.get()), lo), hi))
    except (tk.TclError, ValueError):
        return default


def getf(var, default, lo, hi):
    try:
        return float(min(max(float(var.get()), lo), hi))
    except (tk.TclError, ValueError):
        return default
