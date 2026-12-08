"""Область графиков: четыре оси, отрисовка, масштаб, рисование мышью."""
import tkinter as tk
from tkinter import ttk

import matplotlib
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from .help import HelpWindow
from .options import geti


def span(v, zero_floor=False):
    lo, hi = min(float(np.min(v)), 0.0), max(float(np.max(v)), 0.0)
    if hi - lo < 1e-9:
        hi = lo + 1.0
    pad = 0.12 * (hi - lo)
    return (0.0 if (zero_floor and lo >= 0) else lo - pad), hi + pad


class PlotPanel(ttk.Frame):
    def __init__(self, parent, opts, app):
        super().__init__(parent)
        self.o, self.app = opts, app
        self.pan = self.zsel = self.press = None
        self.drawing, self.last = False, None
        self.maxed = None
        self.dyn, self.static = [], []
        self.shown = np.zeros(0, dtype=int)
        self._ml_view = None
        self._build_toolbar()
        self._build_figure()

    # ----------------------------------------------------------------- панель над графиками
    def _build_toolbar(self):
        o = self.o
        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=4, pady=(4, 0))
        r1 = ttk.Frame(bar)
        r1.pack(fill="x")

        if self.app.on_menu is not None:
            ttk.Button(r1, text="Меню", command=self.app.on_menu,
                       style="Small.TButton").pack(side="left", padx=(0, 8))

        for txt, val in (("↔ Сдвиг", "pan"), ("□ Рамка", "zoom"), ("Рисовать", "draw")):
            ttk.Radiobutton(r1, text=txt, value=val, variable=o.mouse, style="Toolbutton").pack(side="left", padx=2)
        self.snap_chk = ttk.Checkbutton(r1, text="уровни 0/1", variable=o.snap)
        o.mouse.trace_add("write", lambda *a: self._sync_snap())
        self._sync_snap()
        ttk.Button(r1, text="Показать всё", command=self.show_all, style="Small.TButton").pack(side="right", padx=2)
        self.zoom_btn_toggle = ttk.Button(r1, text="Масштаб ▸", command=self.toggle_zoom_row, style="Small.TButton")
        self.zoom_btn_toggle.pack(side="right", padx=2)
        ttk.Button(r1, text="? Справка", command=lambda: HelpWindow.show(self.winfo_toplevel()),
                   style="Small.TButton").pack(side="right", padx=2)

        r2 = self.zoom_row = ttk.Frame(bar)     # кнопки масштаба — скрыты, открываются кнопкой «Масштаб»

        def zoom_buttons(group):
            for t, w, fc in (("x+", "x", 0.7), ("x−", "x", 1 / 0.7), ("y+", "y", 0.7), ("y−", "y", 1 / 0.7)):
                ttk.Button(r2, text=t, width=3, style="Small.TButton",
                           command=lambda w=w, fc=fc: self.zoom_btn(group, w, fc)).pack(side="left", padx=1)

        ttk.Label(r2, text="Сигналы:").pack(side="left", padx=(0, 4))
        zoom_buttons("sig")
        ttk.Label(r2, text="R(τ):").pack(side="left", padx=(14, 4))
        zoom_buttons("R")
        ttk.Label(r2, text="окно:").pack(side="left", padx=(14, 4))
        self.pos_scale = ttk.Scale(r2, from_=0, to=1, length=120, command=self.on_pos)
        self.pos_scale.pack(side="left", fill="x", expand=True)

    def apply_font(self):
        """Подписи уже созданы со старым шрифтом: обновить их и перерисовать."""
        family = matplotlib.rcParams["font.family"]

        for ax in self.axes:
            ax.title.set_fontfamily(family)
            ax.xaxis.label.set_fontfamily(family)
            ax.yaxis.label.set_fontfamily(family)

            for lab in ax.get_xticklabels() + ax.get_yticklabels():
                lab.set_fontfamily(family)

        self.refresh_static()
        self.update(True)

    def toggle_zoom_row(self):
        if self.zoom_row.winfo_ismapped():
            self.zoom_row.pack_forget()
            self.zoom_btn_toggle.configure(text="Масштаб ▸")
        else:
            self.zoom_row.pack(fill="x", pady=(3, 0))
            self.zoom_btn_toggle.configure(text="Масштаб ▾")

    def _sync_snap(self):
        if self.o.mouse.get() == "draw":
            self.snap_chk.pack(side="left", padx=10)
        else:
            self.snap_chk.pack_forget()

    # ----------------------------------------------------------------- фигура
    def _build_figure(self):
        self.fig = Figure(figsize=(11, 8.5), constrained_layout=True)
        axs = self.fig.subplots(4, 1, gridspec_kw={"height_ratios": [1, 1, 1.2, 1.4]})
        self.axes = list(axs)
        self.ax1, self.ax2, self.ax3, self.ax4 = axs
        self.ax2.sharex(self.ax1)
        self.ax3.sharex(self.ax1)
        self.ax3.set_xlabel("t")
        self.ax4.set_xlabel("лаг τ")
        self.ax4.set_ylabel("R(τ)")
        for ax in (self.ax1, self.ax2):
            ax.tick_params(labelbottom=False)
        for ax in axs:
            ax.grid(alpha=0.25)
        self.specs = [ax.get_subplotspec() for ax in self.axes]
        self.canvas = FigureCanvasTkAgg(self.fig, master=self)
        w = self.canvas.get_tk_widget()
        w.configure(width=420, height=260)
        w.pack(fill="both", expand=True)
        cv = self.canvas
        cv.mpl_connect("button_press_event", self.on_press)
        cv.mpl_connect("motion_notify_event", self.on_motion)
        cv.mpl_connect("button_release_event", self.on_release)
        cv.mpl_connect("scroll_event", self.on_scroll)

    # ----------------------------------------------------------------- пределы осей
    def reset_view(self, N):
        self.ax1.set_xlim(0, min(N, 1000))
        self._ml_view = None
        self.pos_scale.configure(to=N)
        self.pos_scale.set(0)

    def set_maxlag_view(self, ml):
        if ml != self._ml_view:
            self.ax4.set_xlim(-1, ml * 1.02)
            self._ml_view = ml

    def set_ylims(self, top=True):
        a = self.app
        r = a.R if a.Rth is None or not self.o.theory.get() else np.concatenate([a.R, a.Rth])
        self.ax4.set_ylim(*span(r, zero_floor=True))
        self.ax2.set_ylim(*span(a.sig))
        self.ax3.set_ylim(*span(a.sig))
        if top:
            self.ax1.set_ylim(*span(a.raw))

    # ----------------------------------------------------------------- отрисовка
    def refresh_static(self):
        for a in self.static:
            a.remove()
        raw = self.app.raw
        t = np.arange(len(raw))
        lw = self.o.lw.get()
        self.static = list(self.ax1.step(t, raw, where="post", color="tab:blue", lw=lw))
        self.static.append(self.ax1.fill_between(t, 0, raw, step="post", color="tab:blue", alpha=0.15))
        mu = float(raw.mean()) if len(raw) else 0.0
        self.static.append(self.ax1.axhline(mu, ls="--", color="tab:red", lw=max(1.0, lw * 0.6)))
        self.ax1.set_title(f"x(t)    среднее ⟨x⟩ = {mu:.3g}",
                           loc="left")
        self.canvas.draw_idle()

    def update(self, now=False):
        a, o = self.app, self.o
        for art in self.dyn:
            try:
                art.remove()
            except (ValueError, NotImplementedError):
                pass
        self.dyn = []
        sig, lag, cyc = a.sig, a.lag, o.cyclic.get()
        lw = o.lw.get()
        N = len(sig)
        t = np.arange(N)
        if cyc:
            xs = np.roll(sig, lag)
        else:
            xs = np.zeros(N)
            if lag < N:
                xs[lag:] = sig[: N - lag]
        sw = o.stepwise.get()
        xl = "x(t) − ⟨x⟩" if o.center.get() else "x(t)"
        xlt = xl.replace("(t)", "(t−τ)")

        # 2: сдвинутая копия
        self.dyn += self.ax2.step(t, xs, where="post", color="tab:orange", lw=lw)
        if cyc and lag > 0:
            self.dyn.append(self.ax2.axvspan(0, lag, color="gray", alpha=0.15))
        self.dyn.append(self.ax2.axvline(lag, ls="--", color="gray", lw=1.2))
        self.ax2.set_title(f"{xlt}" + ("   (сдвиг по кругу)" if cyc else "   (сдвиг, слева нули)"), loc="left")

        # 3: наложение и область совпадения
        self.dyn += self.ax3.step(t, sig, where="post", color="tab:blue", lw=lw * 0.8, alpha=0.85)
        self.dyn += self.ax3.step(t, xs, where="post", color="tab:orange", lw=lw * 0.8, alpha=0.85)
        m = np.where(sig * xs > 0, np.sign(sig) * np.minimum(np.abs(sig), np.abs(xs)), 0.0)
        self.dyn.append(self.ax3.fill_between(t, 0, m, where=m > 0, step="post", color="tab:green", alpha=0.75))
        self.dyn.append(self.ax3.fill_between(t, 0, m, where=m < 0, step="post", color="tab:red", alpha=0.6))
        Rk = float(a.R[min(lag, len(a.R) - 1)])
        if sw and a.phase == 0:
            ttl = f"этап 1/2: наложение, τ = {lag}"
        elif sw:
            ttl = f"этап 2/2: τ = {lag},  R = {Rk:.4g}"
        else:
            ttl = f"наложение, τ = {lag}   (R = {Rk:.4g})"
        self.ax3.set_title(ttl, loc="left")

        # 4: столбики R(τ)
        step = geti(o.step, 5, 1, 5000)
        a.reach = reach = min(max(a.reach, lag), a.maxlag)
        lags = np.arange(0, reach + 1, step)
        if lags[-1] != reach:
            lags = np.append(lags, reach)
        body = lags[lags != lag]
        cur = a.phase == 1
        self.shown = np.append(body, lag) if cur else body
        width = step * 0.85
        kw = dict(width=width, edgecolor="black", linewidth=0.4)
        if len(body):
            self.dyn.append(self.ax4.bar(body, a.R[body], color="tab:blue", **kw))
        if cur:
            self.dyn.append(self.ax4.bar([lag], [a.R[lag]], color="tab:orange", **kw))
        if a.Rth is not None and o.theory.get():
            self.dyn += self.ax4.plot(np.arange(len(a.Rth)), a.Rth, color="crimson", lw=lw, label="теория")
            self.dyn.append(self.ax4.legend(loc="upper right"))
        if a.picked is not None and a.picked in set(self.shown.tolist()):
            self._annotate(a.picked, width)
        self.dyn.append(self.ax4.axvline(lag, ls="--", color="gray", lw=1))
        self.ax4.set_title("R(τ)",
                           loc="left")
        (self.canvas.draw if now else self.canvas.draw_idle)()

    def _annotate(self, l, width):
        v = float(self.app.R[l])
        x0, x1 = self.ax4.get_xlim()
        y0, y1 = self.ax4.get_ylim()
        fx = (l - x0) / (x1 - x0)
        fy = (v - y0) / (y1 - y0)
        right = fx > 0.7
        tx = max(fx - 0.04, 0.22) if right else min(fx + 0.04, 0.78)
        ty = 0.52 if fy > 0.6 else 0.95
        self.dyn.append(self.ax4.bar([l], [v], width=width, fill=False, edgecolor="red", linewidth=1.6))
        self.dyn.append(self.ax4.annotate(
            f"τ = {l}\nR = {v:.5g}", xy=(l, v), xycoords="data", xytext=(tx, ty),
            textcoords="axes fraction", ha="right" if right else "left", va="top",
            bbox=dict(boxstyle="round,pad=0.3", fc="lightyellow", ec="red", alpha=0.95),
            arrowprops=dict(arrowstyle="->", color="red"), annotation_clip=True))

    # ----------------------------------------------------------------- масштаб / вид
    def show_all(self):
        self.ax1.set_xlim(0, len(self.app.raw))
        self.ax4.set_xlim(-1, self.app.maxlag * 1.02)
        self.set_ylims()
        self.canvas.draw_idle()

    def on_pos(self, v):
        x0, x1 = self.ax1.get_xlim()
        s = float(v)
        self.ax1.set_xlim(s, s + (x1 - x0))
        self.canvas.draw_idle()

    def scale_axis(self, ax, which, f, c):
        lim = ax.get_xlim() if which == "x" else ax.get_ylim()
        n0, n1 = c - (c - lim[0]) * f, c + (lim[1] - c) * f
        if which == "x":
            full = (-1, self.app.maxlag * 1.02) if ax is self.ax4 else (0, len(self.app.raw))
            if n1 - n0 < 3:
                return
            if n1 - n0 > full[1] - full[0]:
                n0, n1 = full
            ax.set_xlim(n0, n1)
        else:
            if n1 - n0 < 1e-9:
                return
            ax.set_ylim(n0, n1)

    def zoom_btn(self, group, which, f):
        axes = [self.ax1, self.ax2, self.ax3] if group == "sig" else [self.ax4]
        for ax in (axes[:1] if which == "x" else axes):
            lim = ax.get_xlim() if which == "x" else ax.get_ylim()
            self.scale_axis(ax, which, f, (lim[0] + lim[1]) / 2)
        self.canvas.draw_idle()

    def on_scroll(self, e):
        if e.inaxes is None or e.xdata is None:
            return
        f = 0.88 if e.button == "up" else 1 / 0.88
        if e.key in ("shift", "control", "ctrl", "cmd", "super"):
            self.scale_axis(e.inaxes, "y", f, e.ydata)
        else:
            self.scale_axis(e.inaxes, "x", f, e.xdata)
        self.canvas.draw_idle()

    def toggle_max(self, ax):
        """Развернуть один график на всё окно / вернуть сетку из четырёх графиков."""
        if self.maxed is not None:
            m = self.maxed
            m.set_subplotspec(self.specs[self.axes.index(m)])
            for a in self.axes:
                a.set_visible(True)
            for a in (self.ax1, self.ax2):
                a.tick_params(labelbottom=False)
            self.maxed = None
        else:
            gs = self.fig.add_gridspec(1, 1)
            for a in self.axes:
                a.set_visible(a is ax)
            ax.set_subplotspec(gs[0])
            ax.tick_params(labelbottom=True)
            self.maxed = ax
        self.canvas.draw_idle()

    # ----------------------------------------------------------------- мышь
    def on_press(self, e):
        if e.inaxes is None:
            return
        mode = self.o.mouse.get()
        draw_here = mode == "draw" and e.inaxes is self.ax1
        self.press = (e.inaxes, e.x, e.y)
        if e.button == 1 and getattr(e, "dblclick", False) and not draw_here:
            self.press = self.pan = None
            self.toggle_max(e.inaxes)
            return
        if e.button in (2, 3) or (e.button == 1 and mode == "pan"):
            self.pan = (e.inaxes, e.x, e.y, e.inaxes.get_xlim(), e.inaxes.get_ylim())
        elif e.button == 1 and draw_here:
            self.drawing, self.last = True, None
            self.paint(e)
        elif e.button == 1 and mode == "zoom" and e.xdata is not None:
            r = e.inaxes.add_patch(Rectangle((e.xdata, e.ydata), 0, 0, fill=False, ls="--", ec="black", lw=1))
            self.zsel = (e.inaxes, e.x, e.y, e.xdata, e.ydata, r)

    def on_motion(self, e):
        if self.pan is not None:
            ax, px, py, (x0, x1), (y0, y1) = self.pan
            bb = ax.bbox
            dx = (e.x - px) / bb.width * (x1 - x0)
            dy = (e.y - py) / bb.height * (y1 - y0)
            ax.set_xlim(x0 - dx, x1 - dx)
            ax.set_ylim(y0 - dy, y1 - dy)
            self.canvas.draw_idle()
        elif self.zsel is not None:
            ax, px, py, x0, y0, r = self.zsel
            if e.inaxes is ax and e.xdata is not None:
                r.set_xy((min(x0, e.xdata), min(y0, e.ydata)))
                r.set_width(abs(e.xdata - x0))
                r.set_height(abs(e.ydata - y0))
                self.canvas.draw_idle()
        elif self.drawing and e.inaxes is self.ax1:
            self.paint(e)

    def on_release(self, e):
        pr, self.press = self.press, None
        click = (e is not None and pr is not None and pr[0] is self.ax4 and e.inaxes is self.ax4
                 and e.button == 1 and e.xdata is not None and abs(e.x - pr[1]) < 5 and abs(e.y - pr[2]) < 5)
        self.pan = None
        if self.zsel is not None:
            ax, px, py, x0, y0, r = self.zsel
            self.zsel = None
            r.remove()
            if (e is not None and e.inaxes is ax and e.xdata is not None
                    and abs(e.x - px) > 6 and abs(e.y - py) > 6):
                xa, xb = sorted((x0, e.xdata))
                ya, yb = sorted((y0, e.ydata))
                if xb - xa < 3:
                    c = (xa + xb) / 2
                    xa, xb = c - 1.5, c + 1.5
                ax.set_xlim(xa, xb)
                ax.set_ylim(ya, yb)
            self.canvas.draw_idle()
        if self.drawing:
            self.drawing = False
            self.app.on_draw_done()
        if click:
            self.pick_bar(e.xdata)

    def pick_bar(self, x):
        """Клик по столбику R(τ): подсветить его и показать значение."""
        sh = self.shown
        if len(sh) == 0:
            return
        step = geti(self.o.step, 5, 1, 5000)
        l = int(sh[int(np.argmin(np.abs(sh - x)))])
        if abs(x - l) <= max(0.5, step * 0.5):
            self.app.picked = l
            self.app.stop()
            self.app.set_lag(l, phase=1)
        else:
            self.app.picked = None
            self.update()

    def paint(self, e):
        if e.xdata is None or e.ydata is None:
            return
        raw = self.app.raw
        i = min(max(int(round(e.xdata)), 0), len(raw) - 1)
        y = float(e.ydata)
        snap = self.o.snap.get()
        if snap:
            y = 1.0 if y > 0.5 else 0.0
        if self.last is None:
            idx, vals = np.array([i]), np.array([y])
        else:
            i0, y0 = self.last
            n = abs(i - i0) + 1
            idx = np.linspace(i0, i, n).round().astype(int)
            vals = np.full(n, y) if snap else np.linspace(y0, y, n)
        raw[idx] = vals
        self.last = (i, y)
        self.refresh_static()
        self.app.schedule_live_recompute()
