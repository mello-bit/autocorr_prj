"""Просмотр страниц прилагаемого PDF без внешних программ."""

import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageTk

from .resources import RESOURCE_DIR


class TheoryWindow(tk.Toplevel):
    """Показывает подготовленные страницы stat.pdf с масштабированием."""

    def __init__(self, root):
        super().__init__(root)
        self.title("Теория. Построение автокорреляционных функций процессов")
        self.geometry("1050x850")
        self.minsize(720, 440)
        self.resizable(True, True)
        self.pages = sorted((RESOURCE_DIR / "theory").glob("page-*.png"))
        self.index = 0
        self._source = None
        self._image = None
        self._resize_job = None
        self.page_number = tk.StringVar(self, "1")
        self.zoom = tk.StringVar(self, "По ширине")
        self._build_toolbar()
        self._build_canvas()
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda event: self.close())
        self.bind("<Prior>", lambda event: self.change_page(-1))
        self.bind("<Next>", lambda event: self.change_page(1))
        self.bind("<Left>", lambda event: self.change_page(-1))
        self.bind("<Right>", lambda event: self.change_page(1))
        self._show_page()

    def _build_toolbar(self):
        bar = ttk.Frame(self, padding=8)
        bar.pack(fill="x")
        ttk.Button(bar, text="Назад", command=self.close).pack(side="left")
        self.previous = ttk.Button(
            bar, text="◀", width=3, command=lambda: self.change_page(-1))
        self.previous.pack(side="left", padx=(14, 4))
        ttk.Label(bar, text="Страница").pack(side="left", padx=4)
        entry = ttk.Entry(
            bar, textvariable=self.page_number, width=4, justify="center")
        entry.pack(side="left")
        entry.bind("<Return>", self._jump)
        ttk.Label(bar, text=f"из {len(self.pages)}").pack(side="left", padx=4)
        self.next = ttk.Button(
            bar, text="▶", width=3, command=lambda: self.change_page(1))
        self.next.pack(side="left", padx=4)
        zoom = ttk.Combobox(
            bar, textvariable=self.zoom, width=12, state="readonly",
            values=("По ширине", "75%", "100%", "125%", "150%", "200%"))
        zoom.pack(side="right")
        zoom.bind("<<ComboboxSelected>>", lambda event: self._render())
        ttk.Label(bar, text="Масштаб").pack(side="right", padx=8)

    def _build_canvas(self):
        frame = ttk.Frame(self)
        frame.pack(fill="both", expand=True)
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(frame, background="#c5cad1",
                                highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        vertical = ttk.Scrollbar(
            frame, orient="vertical", command=self.canvas.yview)
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal = ttk.Scrollbar(
            frame, orient="horizontal", command=self.canvas.xview)
        horizontal.grid(row=1, column=0, sticky="ew")
        self.canvas.configure(yscrollcommand=vertical.set,
                              xscrollcommand=horizontal.set)
        self.canvas.bind("<Configure>", self._resize)
        self.canvas.bind("<MouseWheel>", self._wheel)
        self.canvas.bind("<Button-4>", lambda event: self._scroll(-3))
        self.canvas.bind("<Button-5>", lambda event: self._scroll(3))

    def change_page(self, delta):
        index = max(0, min(len(self.pages) - 1, self.index + delta))

        if index != self.index:
            self.index = index
            self._show_page()

    def _jump(self, _event=None):
        try:
            number = int(self.page_number.get())

            if not 1 <= number <= len(self.pages):
                raise ValueError

        except ValueError:
            self.bell()
            self.page_number.set(str(self.index + 1))

            return "break"

        self.index = number - 1
        self._show_page()

        return "break"

    def _show_page(self):

        if not self.pages:
            self.canvas.create_text(
                24, 24, anchor="nw", text="Страницы теории не найдены.")
            self.previous.state(["disabled"])
            self.next.state(["disabled"])

            return

        with Image.open(self.pages[self.index]) as image:
            self._source = image.convert("RGB")

        self.page_number.set(str(self.index + 1))
        self.previous.state(["disabled"] if self.index == 0 else ["!disabled"])
        last = self.index == len(self.pages) - 1
        self.next.state(["disabled"] if last else ["!disabled"])
        self._render()
        self.canvas.yview_moveto(0)
        self.canvas.xview_moveto(0)

    def _render(self):

        if self._source is None:

            return

        available = max(100, self.canvas.winfo_width() - 32)

        if self.zoom.get() == "По ширине":
            width = available
        else:
            percent = int(self.zoom.get().rstrip("%"))
            width = round(self._source.width * 96 / 180 * percent / 100)

        height = round(width * self._source.height / self._source.width)
        resized = self._source.resize((width, height), Image.Resampling.LANCZOS)
        self._image = ImageTk.PhotoImage(resized, master=self)
        x = max(16, (self.canvas.winfo_width() - width) // 2)
        self.canvas.delete("all")
        self.canvas.create_image(x, 16, image=self._image, anchor="nw")
        self.canvas.configure(scrollregion=(0, 0, width + 32, height + 32))

    def _resize(self, _event):

        if self._resize_job is not None:
            self.after_cancel(self._resize_job)

        self._resize_job = self.after(100, self._resized)

    def _resized(self):
        self._resize_job = None
        self._render()

    def _wheel(self, event):
        delta = -int(event.delta / 120) or (-1 if event.delta > 0 else 1)

        return self._scroll(delta * 3)

    def _scroll(self, amount):
        self.canvas.yview_scroll(amount, "units")

        return "break"

    def close(self):

        if self._resize_job is not None:
            self.after_cancel(self._resize_job)

        self.destroy()
