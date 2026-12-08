"""Левая панель: выбор процесса, его параметры (только нужные), режимы и вид."""
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

from ..processes import PROCESSES
from .fonts import CYRILLIC_FAMILIES, FAMILIES
from .options import getf


class ControlPanel(ttk.Frame):
    def __init__(self, parent, opts, app):
        super().__init__(parent, padding=(6, 6))
        self.o, self.app = opts, app
        self.proc = PROCESSES[0]
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 4))
        ttk.Button(bar, text="Скрыть", command=lambda: self.app.hide_panel(),
                   style="Small.TButton").pack(side="right")
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True)
        t1, t2 = ttk.Frame(nb, padding=8), ttk.Frame(nb, padding=8)
        nb.add(t1, text="Процесс")
        nb.add(t2, text="Режимы и вид")
        self._build_process_tab(t1)
        self._build_modes_tab(t2)

    # ------------------------------------------------------------------ вкладки
    def _build_process_tab(self, tab):
        o = self.o
        cb = ttk.Combobox(tab, textvariable=o.process, values=[p.name for p in PROCESSES],
                          state="readonly", width=18)
        cb.pack(fill="x", pady=(2, 6))
        cb.bind("<<ComboboxSelected>>", lambda e: self.app.on_process_change())

        # описание процесса: по умолчанию свёрнуто (для показа в большой аудитории)
        self.phys_btn = ttk.Button(tab, text="Описание ▸", command=self.toggle_physics, style="Small.TButton")
        self.phys_btn.pack(anchor="w", pady=(0, 4))
        self.phys_box = ttk.Frame(tab)
        self.phys_box.pack(fill="x")
        self.physics = tk.Text(self.phys_box, height=10, width=10, wrap="word", relief="solid", borderwidth=1,
                               background="#f7f7f2", padx=6, pady=4, font="TkDefaultFont")
        self.physics.configure(state="disabled")
        self.physics_on = False

        ttk.Label(tab, text="Параметры:").pack(anchor="w")
        self.params_frame = ttk.Frame(tab)
        self.params_frame.pack(fill="x", pady=(2, 2))
        self.info = ttk.Label(tab, text="", style="Info.TLabel", wraplength=280, justify="left")
        self.info.pack(anchor="w", pady=(0, 6))

        ttk.Separator(tab).pack(fill="x", pady=4)
        g = ttk.Frame(tab)
        g.pack(fill="x")
        ttk.Label(g, text="N отсчётов").grid(row=0, column=0, sticky="w", pady=2)
        e = ttk.Entry(g, textvariable=o.n, width=9)
        e.grid(row=0, column=1, sticky="w", padx=8)
        e.bind("<Return>", lambda ev: self.app.generate())
        ttk.Label(g, text="макс. лаг").grid(row=1, column=0, sticky="w", pady=2)
        e = ttk.Entry(g, textvariable=o.maxlag, width=9)
        e.grid(row=1, column=1, sticky="w", padx=8)
        e.bind("<Return>", lambda ev: self.app.recompute())
        e.bind("<FocusOut>", lambda ev: self.app.recompute())

        ttk.Button(tab, text="Новая реализация", command=self.app.generate).pack(fill="x", pady=(10, 4))
        self.clear_btn = ttk.Button(tab, text="Очистить рисунок", command=self.app.clear)
        self._clear_pack = dict(fill="x", pady=2)

    def _build_modes_tab(self, tab):
        o = self.o
        rc = self.app.recompute

        def chk(text, var, cmd=None, **kw):
            ttk.Checkbutton(tab, text=text, variable=var, command=cmd, **kw).pack(anchor="w", pady=2)

        ttk.Label(tab, text="Шрифт").pack(anchor="w")
        box = ttk.Combobox(tab, textvariable=o.font, values=FAMILIES, state="readonly", width=18)
        box.pack(fill="x", pady=2)
        box.bind("<<ComboboxSelected>>", lambda e: self.app.on_font())
        self._font_box = box
        self._hint_font = tkfont.Font(root=tab, family="DejaVu Sans", size=11)
        self.font_hint = ttk.Label(
            tab, text="", style="Hint.TLabel", wraplength=280, justify="left", font=self._hint_font)
        self.sync_font_hint()
        ttk.Separator(tab).pack(fill="x", pady=6)
        chk("вычесть среднее", o.center, rc)
        chk("нормировать на R(0)", o.norm, rc)
        chk("циклический сдвиг", o.cyclic, rc)
        self.theory_chk = ttk.Checkbutton(tab, text="теоретическая R(τ) (красная линия)", variable=o.theory,
                                          command=self.app.update)
        self.theory_chk.pack(anchor="w", pady=2)
        chk("зациклить анимацию", o.loop)
        ttk.Separator(tab).pack(fill="x", pady=6)
        chk("пауза после каждого этапа\n(наложение → вычисление)", o.stepwise, self.app.on_stepwise)
        f = ttk.Frame(tab)
        f.pack(fill="x", pady=2)
        ttk.Label(f, text="авто-задержка, с (0 = ждать «Далее»):").pack(anchor="w")
        ttk.Entry(f, textvariable=o.hold, width=6).pack(anchor="w", pady=2)
        ttk.Separator(tab).pack(fill="x", pady=6)
        f = ttk.Frame(tab)
        f.pack(fill="x", pady=2)
        ttk.Label(f, text="шаг по τ").grid(row=0, column=0, sticky="w", pady=2)
        ttk.Spinbox(f, from_=1, to=5000, textvariable=o.step, width=6, command=self.app.update).grid(
            row=0, column=1, sticky="w", padx=8)
        ttk.Label(f, text="скорость").grid(row=1, column=0, sticky="w", pady=2)
        ttk.Scale(f, from_=1, to=60, variable=o.speed, length=120).grid(row=1, column=1, sticky="w", padx=8)
        ttk.Separator(tab).pack(fill="x", pady=6)
        ttk.Label(tab, text="Толщина линий:").pack(anchor="w")
        s = ttk.Scale(tab, from_=1.0, to=5.0, variable=o.lw, command=lambda v: self.app.on_linewidth())
        s.pack(fill="x", pady=2)
        self.bind("<Configure>", self._fit_wrap)

    # --------------------------------------------------------------- процесс
    def toggle_physics(self):
        self.physics_on = not self.physics_on
        if self.physics_on:
            self.physics.pack(fill="x", pady=(0, 6))
        else:
            self.physics.pack_forget()
        self.phys_btn.configure(text="Описание ▾" if self.physics_on else "Описание ▸")

    def set_process(self, proc):
        """Перестроить блок параметров: показываются только параметры выбранного процесса."""
        self.proc = proc
        for w in self.params_frame.winfo_children():
            w.destroy()
        vars_ = self.o.param_vars(proc)
        if not proc.params:
            ttk.Label(self.params_frame, text="— нет параметров —", style="Hint.TLabel").pack(anchor="w")
        for r, q in enumerate(proc.params):
            ttk.Label(self.params_frame, text=q.label).grid(row=r, column=0, sticky="w", pady=2)
            e = ttk.Entry(self.params_frame, textvariable=vars_[q.key], width=9)
            e.grid(row=r, column=1, sticky="w", padx=8)
            e.bind("<Return>", lambda ev: self.app.generate())
            e.bind("<KeyRelease>", lambda ev: self.refresh_info())
        self.physics.configure(state="normal")
        self.physics.delete("1.0", "end")
        self.physics.insert("1.0", proc.physics)
        self.physics.configure(state="disabled")
        if proc.drawable:
            self.clear_btn.pack(**self._clear_pack)
        else:
            self.clear_btn.pack_forget()
        self.refresh_info()

    def get_params(self, proc=None):
        """Прочитать параметры (с ограничением диапазона); исправленные значения пишутся обратно."""
        proc = proc or self.proc
        vars_ = self.o.param_vars(proc)
        out = {}
        for q in proc.params:
            v = getf(vars_[q.key], q.default, q.lo, q.hi)
            if q.integer:
                v = int(round(v))
            out[q.key] = v
            vars_[q.key].set(f"{v:g}")
        return out

    def peek_params(self):
        """Как get_params, но не трогает поля ввода (для подсказки во время набора)."""
        vars_ = self.o.param_vars(self.proc)
        out = {}
        for q in self.proc.params:
            try:
                v = float(vars_[q.key].get())
            except ValueError:
                v = q.default
            v = min(max(v, q.lo), q.hi)
            out[q.key] = int(round(v)) if q.integer else v
        return out

    def refresh_info(self):
        try:
            self.info.configure(text=self.proc.info(self.peek_params()))
        except Exception:
            self.info.configure(text="")

    def set_theory_available(self, ok):
        self.theory_chk.state(["!disabled"] if ok else ["disabled"])

    def sync_font_hint(self):
        if self.o.font.get() in CYRILLIC_FAMILIES:
            self.font_hint.pack_forget()

            return

        self.font_hint.configure(
            text="В этом шрифте нет кириллицы, русский текст может стать квадратиками. "
                 "Для интерфейса лучше Shantell Sans.")
        self.font_hint.pack(anchor="w", pady=(0, 4), after=self._font_box)

    def _fit_wrap(self, event):
        if event.widget is not self:

            return

        width = max(100, event.width - 24)

        if int(self.info.cget("wraplength")) == width:

            return

        self.info.configure(wraplength=width)
        self.font_hint.configure(wraplength=width)
