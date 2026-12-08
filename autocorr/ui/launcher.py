"""Стартовое меню и окно авторов в оформлении демонстрации."""

import json
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

from PIL import Image, ImageOps, ImageTk

from .resources import RESOURCE_DIR
from .style import apply_style
from .theory import TheoryWindow


TITLE = "Построение автокорреляционных функций процессов"
UNIVERSITY = (
    "Московский Государственный Университет им М.В. Ломоносова\n"
    "Факультет вычислительной математики и кибернетики"
)


class IllustratedPage(tk.Canvas):
    """Масштабирует расположение элементов вместе с размером окна."""

    def __init__(self, parent):
        style = ttk.Style(parent)
        background = style.lookup("TFrame", "background") or "#dcdad5"
        super().__init__(parent, background=background, highlightthickness=0)
        self.family = tkfont.nametofont("TkDefaultFont").actual("family")
        self.pack(fill="both", expand=True)
        self.images = []
        self.bind("<Configure>", self._layout)

    def _layout(self, _event):
        self.delete("all")
        self.images.clear()
        self.draw(self.winfo_width(), self.winfo_height())

    def draw(self, width, height):
        raise NotImplementedError

    def picture(self, image, x, y, width, height, crop=False):
        size = (max(1, int(width)), max(1, int(height)))

        if crop:
            scaled = ImageOps.fit(image, size, Image.Resampling.LANCZOS)
        else:
            scaled = ImageOps.contain(image, size, Image.Resampling.LANCZOS)

        photo = ImageTk.PhotoImage(scaled, master=self)
        self.images.append(photo)
        self.create_image(x, y, image=photo)


class MenuPage(IllustratedPage):
    """Шапка и четыре действия по образцу пользователя."""

    def __init__(self, parent, launcher):
        super().__init__(parent)
        self.logos = []

        for name in ("msu.png", "cmc.png"):
            with Image.open(RESOURCE_DIR / name) as image:
                self.logos.append(image.convert("RGBA"))

        self.buttons = []
        actions = (
            ("Демонстрация", launcher.open_demo),
            ("Теория", launcher.open_theory),
            ("Авторы", launcher.open_authors),
            ("Выход", launcher.close),
        )

        for text, command in actions:
            button = ttk.Button(self, text=text, command=command,
                                style="Big.TButton")
            self.buttons.append(button)

    def draw(self, width, height):
        logo_size = min(width * 0.115, height * 0.19)
        self.picture(self.logos[0], width * 0.235, height * 0.11,
                     logo_size, logo_size)
        self.picture(self.logos[1], width * 0.765, height * 0.11,
                     logo_size, logo_size)
        header_font = tkfont.Font(
            family=self.family, size=max(8, min(16, int(width / 105))))

        while header_font.measure(UNIVERSITY.splitlines()[0]) > width * 0.43:
            header_font.configure(size=header_font.cget("size") - 1)

        self.create_text(
            width / 2, height * 0.13, text=UNIVERSITY, justify="center",
            font=header_font)
        self.header_font = header_font
        self.create_text(
            width / 2, height * 0.25, text=TITLE, width=width * 0.88,
            justify="center",
            font=(self.family, max(17, min(26, int(width / 57))), "bold"))
        button_width = 330
        button_height = max(43, min(58, height * 0.048))
        spacing = button_height + max(9, height * 0.017)

        for index, button in enumerate(self.buttons):
            self.create_window(
                width / 2, height * 0.585 + index * spacing,
                window=button, width=button_width, height=button_height)


class AuthorsPage(IllustratedPage):
    """Две фотографии, подписи и общая строка руководителя."""

    def __init__(self, parent):
        super().__init__(parent)
        data = json.loads((RESOURCE_DIR / "authors.json").read_text("utf-8"))
        self.authors = data["authors"]
        self.supervisor = data["supervisor"]
        self.photos = []

        for author in self.authors:
            path = RESOURCE_DIR / author["photo"]
            photo = None

            if path.is_file():
                with Image.open(path) as image:
                    photo = ImageOps.exif_transpose(image).convert("RGB")

            self.photos.append(photo)

        self.back = ttk.Button(self, text="Назад", command=parent.destroy,
                               style="Big.TButton")

    def draw(self, width, height):
        self.badge_fonts = []
        side = min(width * 0.215, height * 0.35)
        middle = height * 0.375
        font_size = max(14, min(23, int(width / 55)))

        for index, author in enumerate(self.authors):
            x = width * (0.34 if index == 0 else 0.66)
            photo = self.photos[index]

            if photo is None:
                self.create_rectangle(
                    x - side / 2, middle - side / 2,
                    x + side / 2, middle + side / 2,
                    fill="#c5cad1", outline="")
                self.create_text(
                    x, middle, text="Место для фотографии", width=side * 0.8,
                    justify="center", fill="#555555",
                    font=(self.family, max(12, font_size - 4)))
            else:
                self.picture(photo, x, middle, side, side, crop=True)

            self._badge(
                x, height * 0.635, text=author["name"],
                width=width * 0.30, justify="center",
                font=(self.family, font_size, "bold"))

        self._badge(
            width / 2, height * 0.735,
            text=f"Научный руководитель: {self.supervisor}",
            width=width * 0.88, justify="center",
            font=(self.family, max(13, font_size - 1), "bold"))
        self.create_window(width / 2, height * 0.835, window=self.back)

    def _badge(self, x, y, **options):
        available = options.pop("width")
        font = tkfont.Font(font=options.pop("font"))

        while font.measure(options["text"]) > available:
            font.configure(size=font.cget("size") - 1)

        self.badge_fonts.append(font)
        options["font"] = font
        text = self.create_text(x, y, fill="white", **options)
        left, top, right, bottom = self.bbox(text)
        background = self.create_rectangle(
            left - 12, top - 10, right + 12, bottom + 10,
            fill="#0b5394", outline="")
        self.tag_lower(background, text)


class Launcher:
    """Один корень Tk и повторно используемая демонстрация."""

    def __init__(self, root):
        self.root = root
        self.demo = None
        self.demo_window = None
        self.theory = None
        self.authors = None
        root.title(TITLE)
        apply_style(root)
        MenuPage(root, self)
        root.protocol("WM_DELETE_WINDOW", self.close)

    def open_demo(self):

        if self.demo_window is None:
            from .app import App

            self.demo_window = tk.Toplevel(self.root)
            self.demo_window.geometry(self.root.geometry())
            self.demo_window.minsize(760, 480)
            self.demo = App(self.demo_window, on_menu=self.show_menu)
            self.demo_window.protocol("WM_DELETE_WINDOW", self.show_menu)

        self.root.withdraw()
        self.demo_window.deiconify()
        self.demo_window.lift()
        self.demo_window.focus_set()

    def show_menu(self):
        self.demo.stop()

        if self.demo._live_job is not None:
            self.demo.root.after_cancel(self.demo._live_job)
            self.demo._live_job = None

        self.demo.dock._cancel_slide()
        self.demo_window.withdraw()
        self.root.deiconify()
        self.root.lift()

    def open_theory(self):

        if self.theory is None or not self.theory.winfo_exists():
            self.theory = TheoryWindow(self.root)

        self.theory.deiconify()
        self.theory.lift()
        self.theory.focus_set()

    def open_authors(self):

        if self.authors is None or not self.authors.winfo_exists():
            self.authors = tk.Toplevel(self.root)
            self.authors.title("Авторы")
            self.authors.geometry("1150x750")
            self.authors.minsize(760, 480)
            self.authors.resizable(True, True)
            AuthorsPage(self.authors)
            self.authors.bind("<Escape>", lambda event: self.authors.destroy())

        self.authors.deiconify()
        self.authors.lift()
        self.authors.focus_set()

    def close(self):

        if self.demo is not None:
            self.demo.stop()
            self.demo.dock._cancel_slide()

            if self.demo._live_job is not None:
                self.demo.root.after_cancel(self.demo._live_job)

        self.root.destroy()
