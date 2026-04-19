import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from ..services.downloader import fetch_video_info, _has_ffmpeg
from ..services.models import DownloadTask
from ..services.queue_manager import DownloadQueue
from ..services.transcription_service import WHISPER_AVAILABLE, WHISPER_MODELS
from ..utils.history import save_to_history
from ..utils.validators import is_valid_youtube_url
from .queue_panel import QueuePanel
from .thumbnail import ThumbnailWidget

QUALITIES = ["best", "720p", "480p", "360p", "audio"]
QUALITY_LABELS = {
    "best": "Melhor qualidade",
    "720p": "720p",
    "480p": "480p",
    "360p": "360p",
    "audio": "Somente áudio (MP3)",
}
BG = "#0f0f17"
SURFACE = "#1e1e2e"
ACCENT = "#3b82f6"
TEXT = "#e2e8f0"
MUTED = "#64748b"


class MainWindow(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("YT Downloader")
        self.configure(bg=BG)
        self.resizable(False, False)

        self._queue = DownloadQueue()
        self._info_cache: dict = {}
        self._fetch_thread: threading.Thread | None = None

        self._build_ui()
        self._set_default_dir()

    # ------------------------------------------------------------------ #
    #  UI                                                                  #
    # ------------------------------------------------------------------ #

    def _build_ui(self) -> None:
        root_frame = tk.Frame(self, bg=BG, padx=20, pady=20)
        root_frame.pack(fill="both", expand=True)

        left = tk.Frame(root_frame, bg=BG)
        left.pack(side="left", fill="both", expand=True)

        right = tk.Frame(root_frame, bg=BG, padx=(16), pady=0)
        right.pack(side="right", fill="y")

        self._build_left(left)
        self._build_right(right)

    def _build_left(self, parent: tk.Frame) -> None:
        self._style_label(parent, "URL do vídeo").pack(anchor="w")
        url_row = tk.Frame(parent, bg=BG)
        url_row.pack(fill="x", pady=(2, 10))

        self._url_var = tk.StringVar()
        url_entry = self._entry(url_row, self._url_var, placeholder="https://www.youtube.com/watch?v=...")
        url_entry.pack(side="left", fill="x", expand=True)

        self._fetch_btn = self._button(url_row, "Buscar", self._fetch_info, width=8)
        self._fetch_btn.pack(side="left", padx=(6, 0))

        # Thumbnail
        self._thumbnail = ThumbnailWidget(parent, bg=SURFACE, relief="flat")
        self._thumbnail.pack(pady=(0, 10))

        # Título do vídeo
        self._title_var = tk.StringVar(value="—")
        tk.Label(parent, textvariable=self._title_var, bg=BG, fg=TEXT,
                 font=("Segoe UI", 9), wraplength=380, justify="left").pack(anchor="w", pady=(0, 10))

        # Qualidade
        self._style_label(parent, "Qualidade").pack(anchor="w")
        self._quality_var = tk.StringVar(value="best")
        quality_menu = ttk.Combobox(
            parent, textvariable=self._quality_var,
            values=[QUALITY_LABELS[q] for q in QUALITIES],
            state="readonly", width=30,
        )
        quality_menu.current(0)
        quality_menu.pack(anchor="w", pady=(2, 10))

        # Diretório de destino
        self._style_label(parent, "Salvar em").pack(anchor="w")
        dir_row = tk.Frame(parent, bg=BG)
        dir_row.pack(fill="x", pady=(2, 14))
        self._dir_var = tk.StringVar()
        self._entry(dir_row, self._dir_var).pack(side="left", fill="x", expand=True)
        self._button(dir_row, "📁", self._choose_dir, width=3).pack(side="left", padx=(6, 0))

        # ---- Seção: Legendas e Transcrição ----
        self._build_subtitle_section(parent)

        # Botão download
        self._dl_btn = tk.Button(
            parent, text="⬇  Download", command=self._start_download,
            bg=ACCENT, fg="white", font=("Segoe UI", 10, "bold"),
            relief="flat", cursor="hand2", padx=14, pady=8,
        )
        self._dl_btn.pack(fill="x", pady=(0, 10))

        # Progress
        self._progress_var = tk.DoubleVar()
        self._progress = ttk.Progressbar(parent, variable=self._progress_var, maximum=100, length=380)
        self._progress.pack(fill="x", pady=(0, 6))

        self._status_var = tk.StringVar(value="Pronto")
        tk.Label(parent, textvariable=self._status_var, bg=BG, fg=MUTED,
                 font=("Segoe UI", 8)).pack(anchor="w")

        if not _has_ffmpeg():
            tk.Label(
                parent,
                text="⚠️  FFmpeg não encontrado — qualidade máxima limitada, MP3 indisponível.",
                bg=BG, fg="#f59e0b", font=("Segoe UI", 8), wraplength=380, justify="left",
            ).pack(anchor="w", pady=(4, 0))

        # Registra o trace somente após todos os atributos existirem
        self._url_var.trace_add("write", self._on_url_change)

    def _build_subtitle_section(self, parent: tk.Frame) -> None:
        """Seção de legendas e transcrição — adicionada de forma incremental."""
        separator = tk.Frame(parent, bg=MUTED, height=1)
        separator.pack(fill="x", pady=(0, 8))

        self._style_label(parent, "Legendas e Transcrição").pack(anchor="w", pady=(0, 6))

        # Checkboxes
        self._sub_var = tk.BooleanVar(value=False)
        self._trans_var = tk.BooleanVar(value=False)

        tk.Checkbutton(
            parent, text="Baixar legenda (yt-dlp)",
            variable=self._sub_var, command=self._on_subtitle_toggle,
            bg=BG, fg=TEXT, selectcolor=SURFACE, activebackground=BG,
            font=("Segoe UI", 9), cursor="hand2",
        ).pack(anchor="w")

        tk.Checkbutton(
            parent, text="Gerar transcrição automática (Whisper)",
            variable=self._trans_var, command=self._on_trans_toggle,
            bg=BG, fg=TEXT, selectcolor=SURFACE, activebackground=BG,
            font=("Segoe UI", 9), cursor="hand2",
        ).pack(anchor="w", pady=(2, 8))

        # Linha: idioma + modelo Whisper
        options_row = tk.Frame(parent, bg=BG)
        options_row.pack(fill="x", pady=(0, 10))

        # Dropdown de idioma
        lang_col = tk.Frame(options_row, bg=BG)
        lang_col.pack(side="left", padx=(0, 12))
        self._style_label(lang_col, "Idioma").pack(anchor="w")
        self._lang_var = tk.StringVar(value="pt")
        lang_menu = ttk.Combobox(
            lang_col, textvariable=self._lang_var,
            values=["pt", "en", "auto"], state="readonly", width=8,
        )
        lang_menu.pack(anchor="w", pady=(2, 0))

        # Dropdown de modelo Whisper
        model_col = tk.Frame(options_row, bg=BG)
        model_col.pack(side="left")
        self._style_label(model_col, "Modelo Whisper").pack(anchor="w")
        self._whisper_model_var = tk.StringVar(value="base")
        self._model_menu = ttk.Combobox(
            model_col, textvariable=self._whisper_model_var,
            values=WHISPER_MODELS, state="readonly", width=10,
        )
        self._model_menu.pack(anchor="w", pady=(2, 0))

        # Aviso se faster-whisper não estiver instalado
        if not WHISPER_AVAILABLE:
            tk.Label(
                parent,
                text="⚠️  faster-whisper não instalado — transcrição indisponível.",
                bg=BG, fg="#f59e0b", font=("Segoe UI", 8), wraplength=380, justify="left",
            ).pack(anchor="w", pady=(0, 6))
            self._trans_var.set(False)

        self._on_trans_toggle()  # Sincroniza estado inicial do modelo

    def _on_subtitle_toggle(self) -> None:
        """Ativa transcrição automaticamente se legenda for desmarcada."""
        pass  # Comportamento futuro; hook já conectado

    def _on_trans_toggle(self) -> None:
        """Habilita/desabilita dropdown de modelo conforme checkbox."""
        state = "readonly" if self._trans_var.get() and WHISPER_AVAILABLE else "disabled"
        self._model_menu.configure(state=state)

    def _build_right(self, parent: tk.Frame) -> None:
        self._queue_panel = QueuePanel(parent, bg=BG)
        self._queue_panel.pack(fill="both", expand=True)

    # ------------------------------------------------------------------ #
    #  Helpers de estilo                                                   #
    # ------------------------------------------------------------------ #

    def _style_label(self, parent: tk.Widget, text: str) -> tk.Label:
        return tk.Label(parent, text=text, bg=BG, fg=MUTED, font=("Segoe UI", 8, "bold"))

    def _entry(self, parent: tk.Widget, var: tk.StringVar, placeholder: str = "") -> tk.Entry:
        e = tk.Entry(parent, bg=SURFACE, fg=TEXT,
                     insertbackground=TEXT, relief="flat", font=("Segoe UI", 9), bd=6)

        if placeholder:
            # Placeholder manual — NÃO vincula textvariable para evitar trace prematuro
            e.insert(0, placeholder)
            e.configure(fg=MUTED)

            def on_focus_in(_):
                if e.get() == placeholder:
                    e.delete(0, "end")
                    e.configure(fg=TEXT)

            def on_focus_out(_):
                if not e.get():
                    e.insert(0, placeholder)
                    e.configure(fg=MUTED)
                else:
                    var.set(e.get())

            def on_key(_):
                var.set(e.get())

            e.bind("<FocusIn>", on_focus_in)
            e.bind("<FocusOut>", on_focus_out)
            e.bind("<KeyRelease>", on_key)
        else:
            e.configure(textvariable=var)

        return e

    def _button(self, parent: tk.Widget, text: str, cmd, width: int = 10) -> tk.Button:
        return tk.Button(parent, text=text, command=cmd, bg=SURFACE, fg=TEXT,
                         relief="flat", cursor="hand2", font=("Segoe UI", 9),
                         padx=6, pady=4, width=width)

    # ------------------------------------------------------------------ #
    #  Lógica                                                              #
    # ------------------------------------------------------------------ #

    def _set_default_dir(self) -> None:
        self._dir_var.set(os.path.join(os.path.expanduser("~"), "Downloads"))

    def _choose_dir(self) -> None:
        path = filedialog.askdirectory(initialdir=self._dir_var.get())
        if path:
            self._dir_var.set(path)

    def _on_url_change(self, *_) -> None:
        # Limpa cache ao mudar URL
        self._info_cache = {}
        self._title_var.set("—")

    def _get_url(self) -> str:
        url = self._url_var.get().strip()
        # Ignora se ainda é o texto do placeholder
        return "" if url.startswith("https://www.youtube.com/watch?v=...") else url

    def _selected_quality(self) -> str:
        label = self._quality_var.get()
        return next(k for k, v in QUALITY_LABELS.items() if v == label)

    def _set_status(self, msg: str, color: str = MUTED) -> None:
        self._status_var.set(msg)
        # Atualiza cor do label de status (último widget do left frame)
        for w in self.winfo_children():
            pass  # não precisamos iterar; usamos after para thread-safety

    def _fetch_info(self) -> None:
        url = self._get_url()
        if not is_valid_youtube_url(url):
            messagebox.showerror("URL inválida", "Por favor, insira uma URL válida do YouTube.")
            return

        self._fetch_btn.configure(state="disabled", text="...")
        self._set_status("Buscando informações...")

        def task():
            try:
                info = fetch_video_info(url)
                self._info_cache = info
                thumb = info.get("thumbnail", "")
                title = info.get("title", "Sem título")
                self.after(0, self._on_info_fetched, title, thumb)
            except Exception as e:
                self.after(0, self._on_fetch_error, str(e))

        threading.Thread(target=task, daemon=True).start()

    def _on_info_fetched(self, title: str, thumb: str) -> None:
        self._title_var.set(title)
        if thumb:
            self._thumbnail.load(thumb)
        self._fetch_btn.configure(state="normal", text="Buscar")
        self._set_status("Pronto para baixar")

    def _on_fetch_error(self, error: str) -> None:
        self._fetch_btn.configure(state="normal", text="Buscar")
        self._set_status(f"Erro: {error[:60]}")
        messagebox.showerror("Erro ao buscar vídeo", error)

    def _start_download(self) -> None:
        url = self._get_url()
        output_dir = self._dir_var.get().strip()
        quality = self._selected_quality()

        if not is_valid_youtube_url(url):
            messagebox.showerror("URL inválida", "Insira uma URL válida do YouTube.")
            return
        if not output_dir or not os.path.isdir(output_dir):
            messagebox.showerror("Diretório inválido", "Selecione um diretório de destino válido.")
            return

        title = self._info_cache.get("title", url)
        queue_index = self._queue_panel.add_entry(title, "⏳")

        self._progress_var.set(0)
        self._set_status("Na fila...")

        # Resolve idioma: "auto" vira None para o yt-dlp e Whisper
        lang = self._lang_var.get()
        subtitle_langs = [lang] if lang != "auto" else ["pt", "en"]

        task = DownloadTask(
            url=url,
            output_dir=output_dir,
            quality=quality,
            on_progress=lambda pct, msg: self.after(0, self._on_progress, pct, msg),
            on_complete=lambda t: self.after(0, self._on_complete, t, queue_index),
            on_error=lambda e: self.after(0, self._on_error, e, queue_index),
            title=title,
            # Novos campos — defaults preservam comportamento anterior
            download_subtitles=self._sub_var.get(),
            generate_transcription=self._trans_var.get() and WHISPER_AVAILABLE,
            subtitle_langs=subtitle_langs,
            transcription_model=self._whisper_model_var.get(),
            transcription_language=lang,
        )
        self._queue.add(task)

    def _on_progress(self, percent: float, msg: str) -> None:
        # percent == -1 é usado pelos serviços de legenda/transcrição
        # para atualizar apenas o status sem mexer na barra de progresso
        if percent >= 0:
            self._progress_var.set(percent)
        self._set_status(msg)

    def _on_complete(self, title: str, queue_index: int) -> None:
        self._progress_var.set(100)
        self._set_status(f"✅ Concluído: {title[:50]}")
        self._queue_panel.update_entry(queue_index, title, "✅")
        save_to_history({"title": title, "url": self._get_url(), "quality": self._selected_quality()})

    def _on_error(self, error: str, queue_index: int) -> None:
        self._progress_var.set(0)
        self._set_status(f"❌ Erro: {error[:60]}")
        self._queue_panel.update_entry(queue_index, error, "❌")
        messagebox.showerror("Erro no download", error)
