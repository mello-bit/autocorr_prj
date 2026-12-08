"""Левая панель: тянется за границу, прячется и выезжает поверх графиков."""

import tkinter as tk
import time

from .resize import FigureResize


# Выезд, когда курсор ближе 5 пкс к левому краю окна.
HOVER_PX = 5
SASH = 8
SLIDE_MS = 16
SLIDE_DURATION = 0.16
# Сколько пикселей оставить графикам, когда панель растягивают вправо.
CHART_GAP = 220


class SideDock:
    """Ширина панели мышью. Ниже 1/6 экрана она скрыта и не двигает графики."""

    def __init__(self, root, panel, main, on_docked, mpl_canvas=None):
        self.root = root
        self.panel = panel
        self.main = main
        self.on_docked = on_docked
        self.state = "docked"
        self.width = 0
        self.remembered = 0
        self._x = 0
        self._job = None
        self._drag_job = None
        self._drag_width = None
        self._slide_target = None
        self._placed = False
        self._dragging = False
        self._suppress = False
        self._closing = False
        self._origin = 0
        self._origin_w = 0
        self._rx = self._ry = 0
        self._rw = self._rh = 1
        self._min_w = 1
        self.sash = tk.Frame(
            root, width=SASH, cursor="sb_h_double_arrow",
            bg="#c5cad1", highlightthickness=0, bd=0)
        self.sash.pack_propagate(False)
        self.panel.pack_propagate(False)
        self._sync_geom()
        self.width = self._initial_width()
        self.remembered = self.width
        self.panel.configure(width=self.width)
        self.figure_resize = (
            FigureResize(mpl_canvas) if mpl_canvas is not None else None)
        self._pack_docked()
        self.sash.bind("<Enter>", lambda e: self.sash.configure(bg="#0b5394"))
        self.sash.bind("<Leave>", self._sash_leave)
        self.sash.bind("<ButtonPress-1>", self._press)
        self.sash.bind("<B1-Motion>", self._drag)
        self.sash.bind("<ButtonRelease-1>", self._release)
        self.root.bind("<Configure>", self._root_configure, add="+")
        self.root.bind_all("<Motion>", self._hover, add="+")

    def min_width(self):

        return self._min_w

    def max_width(self):
        room = self._rw - CHART_GAP

        if room < self._min_w:

            return self._min_w

        return room

    def hide(self):
        """Спрятать панель и оставить ширину, на которую она была выдвинута."""

        if self.state == "hidden":

            return

        self._remember()
        self._conceal()
        self._suppress = True

    def toggle(self):

        if self.state == "docked":
            self.hide()

            return

        self._suppress = False
        self.width = max(self.remembered, self._min_w)
        self._remember()
        self._dock()

    def _initial_width(self):
        screen = max(self._min_w * 6, 1)

        return max(self._min_w, min(460, screen // 4))

    def _remember(self, width=None):
        width = self.width if width is None else width

        if width >= self._min_w:
            self.remembered = int(width)

    def _sync_geom(self):
        self._rx = self.root.winfo_rootx()
        self._ry = self.root.winfo_rooty()
        self._rw = max(1, self.root.winfo_width())
        self._rh = max(1, self.root.winfo_height())
        self._min_w = max(1, self.root.winfo_screenwidth() // 6)

    def _pack_docked(self):
        self._cancel_slide()
        self.panel.place_forget()
        self.sash.place_forget()

        if self.main.winfo_manager() != "pack":
            self.panel.pack(side="left", fill="y")
            self.sash.pack(side="left", fill="y")
            self.main.pack(side="left", fill="both", expand=True)
        else:
            self.panel.pack(side="left", fill="y", before=self.main)
            self.sash.pack(side="left", fill="y", before=self.main)

        self.panel.configure(width=self.width)
        self.state = "docked"
        self._closing = False
        self.on_docked(True)

    def _dock(self):
        self._sync_geom()
        self.width = max(self._min_w, min(self.width, self.max_width()))
        self._remember()
        self._pack_docked()

    def _conceal(self):
        self._cancel_slide()
        self.panel.pack_forget()
        self.panel.place_forget()
        self.sash.pack_forget()
        self.sash.place_forget()
        self.state = "hidden"
        self._closing = False
        self._placed = False
        self._x = -self.remembered
        self.on_docked(False)

    def _press(self, event):
        self._cancel_slide()
        self._sync_geom()
        self._dragging = True

        if self.figure_resize is not None:
            self.figure_resize.begin()

        self._origin = event.x_root
        self._origin_w = self.width
        self._suppress = False
        self.sash.grab_set()

    def _drag(self, event):

        if not self._dragging:

            return

        self._drag_width = self._origin_w + event.x_root - self._origin

        if self._drag_job is None:
            self._drag_job = self.root.after(SLIDE_MS, self._flush_drag)

    def _flush_drag(self):
        self._drag_job = None
        width, self._drag_width = self._drag_width, None

        if width is not None:
            self._apply_width(width)

    def _release(self, _event):

        if self._drag_job is not None:
            self.root.after_cancel(self._drag_job)
            self._drag_job = None

        self._flush_drag()
        self._dragging = False

        if self.figure_resize is not None:
            self.figure_resize.finish()

        try:
            self.sash.grab_release()
        except tk.TclError:
            pass

        if self.state == "overlay" and self.width != self._origin_w:
            self._dock()

            return

        if self.state == "docked":
            self._remember()

            return

        if self.state != "docked":
            self._suppress = True

    def _apply_width(self, width):
        least = self._min_w

        if width < least:
            self._remember(self._origin_w)
            self.width = self.remembered

            if self.state != "hidden":
                self._conceal()

            return

        self.width = int(min(width, self.max_width()))

        if self.state == "docked":
            self.panel.configure(width=self.width)

            return

        # Пока панель выезжает поверх графиков, её ширина не двигает их.
        self._cancel_slide()
        self._closing = False
        self.state = "overlay"
        self._place_at(0)

    def _root_configure(self, event):

        if event.widget is not self.root:

            return

        self._sync_geom()

        if self._dragging or self.state != "docked":

            return

        limit = self.max_width()

        if self.width > limit:
            self.width = limit
            self.panel.configure(width=self.width)

    def _hover(self, event):

        if self._dragging or self.state == "docked":

            return

        x = event.x_root - self._rx
        y = event.y_root - self._ry
        inside = 0 <= x < self._rw and 0 <= y < self._rh

        if self._suppress:

            if not inside or x > HOVER_PX:
                self._suppress = False

            return

        if not inside:

            if self.state == "overlay":
                self._dismiss()

            return

        if self.state == "hidden":

            if x <= HOVER_PX:
                self._peek()

            return

        if self.state != "overlay":

            return

        visible_right = self._x + self.width + SASH

        if x <= max(HOVER_PX, visible_right):

            if self._closing:
                self._closing = False
                self._slide(0)

            return

        if self._menu_open():

            return

        self._dismiss()

    def _menu_open(self):
        grab = self.root.grab_current()

        return grab is not None and grab is not self.sash

    def _peek(self):

        if self._dragging or self.state == "docked":

            return

        if self.state == "overlay" and not self._closing:

            return

        self._closing = False
        self.width = max(self.remembered, self._min_w)

        if self.state != "overlay":
            self.state = "overlay"
            self._x = -self.width
            self._placed = False

        self._slide(0)

    def _dismiss(self):

        if self.state != "overlay" or self._closing or self._dragging:

            return

        self._closing = True
        self._slide(-self.width - SASH, self._conceal)

    def _place_at(self, x, lift=False):

        if self._placed and x == self._x and not lift:

            return

        self._x = x
        self._placed = True
        self.panel.place(x=x, y=0, width=self.width, relheight=1)
        self.sash.place(x=x + self.width, y=0, width=SASH, relheight=1)

        if lift:
            self.panel.lift()
            self.sash.lift()

    def _slide(self, target, done=None):

        if self._job is not None and self._slide_target == target:

            return

        if self._job is None and self._placed and self._x == target:

            if done is not None:
                done()

            return

        self._cancel_slide()
        self._slide_target = target
        start = self._x
        started = time.perf_counter()
        distance = abs(target - start) / max(1, self.width + SASH)
        duration = max(0.04, SLIDE_DURATION * distance)

        def step():
            self._job = None
            elapsed = min(1.0, (time.perf_counter() - started) / duration)
            t = elapsed
            t = t * t * (3 - 2 * t)
            self._place_at(round(start + (target - start) * t))

            if elapsed >= 1.0:

                if done is not None:
                    done()

                return

            self._job = self.root.after(SLIDE_MS, step)

        self._place_at(start, lift=True)
        self._job = self.root.after(SLIDE_MS, step)

    def _cancel_slide(self):

        if self._job is not None:
            self.root.after_cancel(self._job)
            self._job = None

    def _sash_leave(self, _event):

        if not self._dragging:
            self.sash.configure(bg="#c5cad1")

