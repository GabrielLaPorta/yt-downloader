import tkinter as tk
from tkinter import ttk

BG = "#0f0f17"
SURFACE = "#1e1e2e"
TEXT = "#e2e8f0"


class QueuePanel(tk.Frame):
    """Painel lateral que exibe a fila e histórico de downloads."""

    def __init__(self, parent: tk.Widget, **kwargs) -> None:
        super().__init__(parent, **kwargs)
        tk.Label(self, text="Fila / Histórico", font=("Segoe UI", 10, "bold"),
                 bg=kwargs.get("bg", BG), fg=TEXT).pack(anchor="w", pady=(0, 4))

        self._listbox = tk.Listbox(
            self, width=38, activestyle="none",
            bg=SURFACE, fg=TEXT, selectbackground="#3b82f6",
            relief="flat", bd=0, font=("Segoe UI", 9),
        )
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self._listbox.yview)
        self._listbox.configure(yscrollcommand=scrollbar.set)

        self._listbox.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def add_entry(self, title: str, status: str = "⏳") -> int:
        """Adiciona item e retorna seu índice."""
        self._listbox.insert(0, f"{status}  {title[:32]}")
        return 0

    def update_entry(self, index: int, title: str, status: str) -> None:
        self._listbox.delete(index)
        self._listbox.insert(index, f"{status}  {title[:32]}")
