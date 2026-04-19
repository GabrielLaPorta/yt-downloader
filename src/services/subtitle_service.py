import os
from typing import Callable
import yt_dlp

# Idiomas suportados em ordem de prioridade
SUPPORTED_LANGS = ["pt", "en"]


def _has_subtitles(info: dict, langs: list[str]) -> bool:
    """Verifica se o vídeo possui legendas manuais ou automáticas nos idiomas pedidos."""
    manual = info.get("subtitles", {})
    auto = info.get("automatic_captions", {})
    return any(lang in manual or lang in auto for lang in langs)


def download_subtitles(
    url: str,
    output_dir: str,
    langs: list[str],
    on_status: Callable[[str], None],
) -> bool:
    """
    Tenta baixar legendas do vídeo via yt-dlp.

    Prioridade: legenda manual → legenda automática.
    Salva arquivos .srt no mesmo diretório do vídeo.

    Retorna True se ao menos uma legenda foi baixada.
    """
    on_status("Buscando legendas...")

    fetch_opts = {"quiet": True, "no_warnings": True, "skip_download": True}
    try:
        with yt_dlp.YoutubeDL(fetch_opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as e:
        on_status(f"Erro ao verificar legendas: {e}")
        return False

    if not _has_subtitles(info, langs):
        on_status("Nenhuma legenda disponível")
        return False

    on_status("Legenda encontrada — baixando...")

    dl_opts = {
        "outtmpl": os.path.join(output_dir, "%(title)s.%(ext)s"),
        "skip_download": True,          # Não baixa o vídeo novamente
        "writesubtitles": True,         # Legendas manuais
        "writeautomaticsub": True,      # Legendas automáticas (fallback)
        "subtitleslangs": langs,
        "subtitlesformat": "srt/vtt",   # Prefere srt, aceita vtt como fallback
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
    }

    try:
        with yt_dlp.YoutubeDL(dl_opts) as ydl:
            ydl.download([url])
        on_status("Legenda baixada com sucesso")
        return True
    except Exception as e:
        on_status(f"Falha ao baixar legenda: {e}")
        return False
