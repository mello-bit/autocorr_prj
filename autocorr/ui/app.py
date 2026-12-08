"""Главное окно: состояние, пересчёт R(τ) и анимация (воспроизведение)."""
from .fonts import register_fonts

register_fonts()

import tkinter as tk
from tkinter import ttk

import numpy as np

from ..core import compute_R
from ..processes import BY_NAME
from .controls import ControlPanel
from .dock import SideDock
from .help import HelpWindow
from .options import Options, getf, geti
from .plots import PlotPanel
from .style import apply_style, set_ui_font


class App:
    def __init__(self, root, on_menu=None):
        self.root = root
        self.on_menu = on_menu
        root.title("Автокорреляционная функция — наглядное построение")
        apply_style(root)
        self.o = Options()
        self.rng = np.random.default_rng()
        self.raw = np.zeros(10)       # исходный сигнал
        self.sig = self.raw           # сигнал после (возможного) вычитания среднего
        self.R = np.zeros(1)
        self.Rth = None               # теоретическая R(τ) (если известна)
        self.maxlag = 1
        self.lag = 0
        self.phase = 1                # 0 = только наложение, 1 = R(τ) вычислено
        self.reach = 0                # наибольший лаг, до которого построены столбики
        self.picked = None
        self.playing = False
        self._job = None
        self._live_job = None
        self._sync = False
        self.proc = BY_NAME[self.o.process.get()]
        self._build_ui()
        root.bind("<F1>", lambda e: HelpWindow.show(root))
        self.on_process_change()

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        self.controls = ControlPanel(self.root, self.o, self)
        self.main = ttk.Frame(self.root)
        self.plots = PlotPanel(self.main, self.o, self)
        self.panel_on = True

        # строка воспроизведения (всегда видна, крупные кнопки)
        self.playrow = p = ttk.Frame(self.main, padding=(4, 4))
        self.playrow.pack(side="top", fill="x")
        self.plots.pack(fill="both", expand=True)

        self.play_btn = ttk.Button(p, text="▶ Пуск", command=self.toggle, width=10, style="Big.TButton")
        self.play_btn.pack(side="left")
        ttk.Button(p, text="◀", width=3, command=self.step_back, style="Big.TButton").pack(side="left", padx=(6, 0))
        ttk.Button(p, text="Далее ▶", command=self.step_forward, width=9, style="Big.TButton").pack(side="left", padx=2)
        ttk.Button(p, text="В начало", command=self.reset_lag, style="Big.TButton").pack(side="left", padx=2)
        ttk.Label(p, text="τ").pack(side="left", padx=(10, 4))
        self.lag_scale = ttk.Scale(p, from_=0, to=1, command=self.on_lag)
        self.lag_scale.pack(side="left", fill="x", expand=True)
        self.panel_btn = ttk.Button(p, text="◀ Панель", command=self.toggle_panel, style="Small.TButton")
        self.panel_btn.pack(side="left", padx=(10, 0))
        self.dock = SideDock(
            self.root, self.controls, self.main, self._on_dock, self.plots.canvas)

    def toggle_panel(self):
        self.dock.toggle()

    def hide_panel(self):
        self.dock.hide()

    def _on_dock(self, docked):
        self.panel_on = docked
        self.panel_btn.configure(text="◀ Панель" if docked else "Панель ▶")

    def on_font(self):
        set_ui_font(self.root, self.o.font.get())
        self.plots.apply_font()
        self.controls.sync_font_hint()

    # ------------------------------------------------------------ процесс / генерация
    def on_process_change(self):
        self.proc = BY_NAME[self.o.process.get()]
        self.controls.set_process(self.proc)
        self.controls.set_theory_available(self.proc.theory(self.controls.peek_params()) is not None)
        if self.proc.drawable:
            self.o.mouse.set("draw")
        elif self.o.mouse.get() == "draw":
            self.o.mouse.set("pan")
        self.generate()

    def generate(self):
        o = self.o
        N = geti(o.n, 4000, 200, 50000)
        o.n.set(N)
        params = self.controls.get_params()
        self.controls.refresh_info()
        self.raw = np.asarray(self.proc.generate(N, params, self.rng), dtype=float)
        self.stop()
        self.picked = None
        self.lag, self.phase, self.reach = 0, 1, 0
        self._sync = True
        self.lag_scale.set(0)
        self._sync = False
        self.plots.reset_view(N)
        self.recompute()

    def clear(self):
        self.raw = np.zeros(len(self.raw))
        self.recompute()
        self.plots.refresh_static()

    def recompute(self, live=False):
        o = self.o
        N = len(self.raw)
        cyc = o.cyclic.get()
        cap = max(1, N - 1 if cyc else N // 2)
        ml = geti(o.maxlag, N // 2, 1, cap)
        o.maxlag.set(ml)
        self.maxlag = ml
        self.lag_scale.configure(to=ml)
        self.lag = min(self.lag, ml)
        self.reach = min(self.reach, ml)
        self.sig = self.raw - self.raw.mean() if o.center.get() else self.raw.copy()
        R = compute_R(self.sig, ml, cyc)
        if o.norm.get() and R[0] > 1e-12:
            R = R / R[0]
        self.R = R
        th = self.proc.theory(self.controls.peek_params())
        self.Rth = th.curve(ml, o.center.get(), o.norm.get()) if th is not None else None
        self.plots.set_maxlag_view(ml)
        self.plots.set_ylims(top=not live)
        if not live:
            self.plots.refresh_static()
        self.update()

    def schedule_live_recompute(self):
        """Пока рисуем мышью — пересчитывать нижние графики не чаще ~20 раз в секунду."""
        if self._live_job is None:
            self._live_job = self.root.after(50, self._live_tick)

    def _live_tick(self):
        self._live_job = None
        self.reach = self.maxlag          # R(τ) целиком, пока рисуем
        self.recompute(live=True)

    def on_draw_done(self):
        """Рисование закончено: показать R(τ) сразу для всех лагов (не только до текущего)."""
        if self._live_job is not None:
            self.root.after_cancel(self._live_job)
            self._live_job = None
        self.reach = self.maxlag
        self.picked = None
        self.recompute()

    def update(self, now=False):
        self.plots.update(now)

    # ------------------------------------------------------------ анимация
    def on_lag(self, v):
        if self._sync:
            return
        self.lag = min(self.maxlag, max(0, int(float(v))))
        self.phase = 1
        self.update()

    def set_lag(self, n, now=False, phase=1):
        self.lag = min(self.maxlag, max(0, int(n)))
        self.phase = phase
        self._sync = True
        try:
            self.lag_scale.set(self.lag)
        finally:
            self._sync = False
        self.update(now)

    def on_stepwise(self):
        self.phase = 1
        self.update()

    def on_linewidth(self):
        self.plots.refresh_static()
        self.update()

    def stop(self):
        self.playing = False
        if self._job is not None:
            try:
                self.root.after_cancel(self._job)
            except Exception:
                pass
            self._job = None
        self.play_btn.configure(text="▶ Пуск")

    def reset_lag(self):
        self.stop()
        self.reach = 0
        self.set_lag(0)

    def advance(self):
        """Один шаг вперёд. В пошаговом режиме шаг = этап (наложение → вычисление). False — конец."""
        o = self.o
        sw = o.stepwise.get()
        if sw and self.phase == 0:
            self.phase = 1
            self.update(True)
            return True
        if self.lag >= self.maxlag:
            if not o.loop.get():
                return False
            n = 0
            self.reach = 0
        else:
            n = min(self.maxlag, self.lag + geti(o.step, 5, 1, 5000))
        self.set_lag(n, now=True, phase=0 if sw else 1)
        return True

    def step_forward(self):
        self.stop()
        self.advance()

    def step_back(self):
        self.stop()
        if self.o.stepwise.get() and self.phase == 1:
            self.phase = 0
            self.update(True)
        elif self.lag > 0:
            self.set_lag(self.lag - geti(self.o.step, 5, 1, 5000), now=True, phase=1)

    def toggle(self):
        if self.playing:
            self.stop()
            return
        self.playing = True
        self.play_btn.configure(text="⏸ Пауза")
        if self.lag >= self.maxlag and self.phase == 1 and not self.o.loop.get():
            self.set_lag(0)
        self.tick()

    def tick(self):
        self._job = None
        if not self.playing:
            return
        if not self.advance():
            self.stop()
            return
        if self.o.stepwise.get():
            hold = getf(self.o.hold, 0.0, 0.0, 30.0)
            if hold <= 0:
                self.stop()
                return
            ms = int(hold * 1000)
        else:
            ms = max(5, int(1000 / getf(self.o.speed, 20, 1, 60)))
        self._job = self.root.after(ms, self.tick)


def main():
    try:  # Windows: чёткий рендер и корректные размеры на экранах с масштабированием
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    import matplotlib
    matplotlib.use("TkAgg")
    root = tk.Tk()
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    w, h = int(min(1500, sw * 0.95)), int(min(1000, sh * 0.9))
    root.geometry(f"{w}x{h}+{(sw - w) // 2}+{max(0, (sh - h) // 8)}")
    root.minsize(760, 480)
    from .launcher import Launcher

    Launcher(root)
    root.mainloop()
