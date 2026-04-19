from dataclasses import dataclass, field
from typing import Callable, Optional


@dataclass
class DownloadTask:
    url: str
    output_dir: str
    quality: str  # "best", "720p", "480p", "360p", "audio"
    on_progress: Callable[[float, str], None] = field(repr=False)
    on_complete: Callable[[str], None] = field(repr=False)
    on_error: Callable[[str], None] = field(repr=False)
    title: Optional[str] = None
    # --- Campos opcionais para legendas/transcrição (não quebram código existente) ---
    download_subtitles: bool = False
    generate_transcription: bool = False
    subtitle_langs: list[str] = field(default_factory=lambda: ["pt", "en"])
    transcription_model: str = "base"       # "tiny" | "base" | "small"
    transcription_language: str = "auto"    # código ISO ou "auto"
