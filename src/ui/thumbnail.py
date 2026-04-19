import io
import threading
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
import requests


class ThumbnailWidget(tk.Label):
    """Exibe a thumbnail do vídeo de forma assíncrona."""

    _PLACEHOLDER_SIZE = (320, 180)

    def __init__(self, parent: tk.Widget, **kwargs) -> None:
        super().__init__(parent, **kwargs)
        self._current_url: str | None = None
        self._show_placeholder()

    def _show_placeholder(self) -> None:
        img = Image.new("RGB", self._PLACEHOLDER_SIZE, color="#1e1e2e")
        self._set_image(img)

    def _set_image(self, img: Image.Image) -> None:
        img.thumbnail(self._PLACEHOLDER_SIZE)
        self._photo = ImageTk.PhotoImage(img)
        self.configure(image=self._photo)

    def load(self, url: str) -> None:
        if url == self._current_url:
            return
        self._current_url = url
        self._show_placeholder()
        threading.Thread(target=self._fetch, args=(url,), daemon=True).start()

    def _fetch(self, url: str) -> None:
        try:
            resp = requests.get(url, timeout=8)
            resp.raise_for_status()
            img = Image.open(io.BytesIO(resp.content))
            # Garante que ainda é a URL mais recente antes de atualizar
            if url == self._current_url:
                self.after(0, self._set_image, img)
        except Exception:
            pass  # Mantém o placeholder em caso de falha
