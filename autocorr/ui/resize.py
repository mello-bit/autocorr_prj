"""Быстрое масштабирование снимка графиков во время изменения размеров."""

from types import SimpleNamespace

from PIL import Image, ImageTk


class FigureResize:
    """Откладывает дорогой рендер Matplotlib до конца движения мыши."""

    def __init__(self, canvas):
        self.canvas = canvas
        self.widget = canvas.get_tk_widget()
        self._resize = canvas.resize
        self._draw = canvas.draw
        self._size = None
        self._pending = None
        self._source = None
        self._photo = None
        self._item = None
        self._preview_job = None
        self._finish_job = None
        self._dragging = False
        self.widget.bind("<Configure>", self._configure)
        self.widget.bind("<Destroy>", self._destroy, add="+")
        canvas.mpl_connect("draw_event", self._drawn)
        canvas.draw = self._draw_or_wait

    def begin(self):
        self._dragging = True
        self._cancel("_finish_job")

    def finish(self):
        self._dragging = False
        self._cancel("_finish_job")
        self._finish_job = self.widget.after_idle(self._commit)

    def _configure(self, event):
        size = (event.width, event.height)

        if min(size) <= 1 or (size == self._size and self._pending is None):

            return

        self._pending = size

        if self._size is None or not hasattr(self.canvas, "renderer"):
            self._commit()

            return

        if self._source is None:
            pixels = self.canvas.buffer_rgba()
            height, width = pixels.shape[:2]
            self._source = Image.frombytes(
                "RGBA", (width, height), pixels.tobytes())

        if self._preview_job is None:
            self._preview_job = self.widget.after(16, self._preview)

        if not self._dragging:
            self._cancel("_finish_job")
            self._finish_job = self.widget.after(140, self._commit)

    def _preview(self):
        self._preview_job = None

        if self._pending is None or self._source is None:

            return

        image = self._source.resize(self._pending, Image.Resampling.BILINEAR)
        self._photo = ImageTk.PhotoImage(image, master=self.widget)

        if self._item is None:
            self._item = self.widget.create_image(
                0, 0, anchor="nw", image=self._photo)
        else:
            self.widget.itemconfigure(self._item, image=self._photo)

        self.widget.tag_raise(self._item)

    def _commit(self):
        self._finish_job = None
        self._cancel("_preview_job")
        size, self._pending = self._pending, None
        self._source = None

        if size is not None:
            self._size = size
            self._resize(SimpleNamespace(width=size[0], height=size[1]))

    def _draw_or_wait(self, *args, **kwargs):

        if self._pending is None:

            return self._draw(*args, **kwargs)

    def _drawn(self, _event):

        if self._pending is None and self._item is not None:
            self.widget.delete(self._item)
            self._item = None
            self._photo = None

    def _cancel(self, attribute):
        job = getattr(self, attribute)

        if job is not None:
            self.widget.after_cancel(job)
            setattr(self, attribute, None)

    def _destroy(self, event):

        if event.widget is self.widget:
            self._cancel("_preview_job")
            self._cancel("_finish_job")
