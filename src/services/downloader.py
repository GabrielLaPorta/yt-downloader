import os
import shutil
import yt_dlp
from .models import DownloadTask
from .subtitle_service import download_subtitles
from .transcription_service import transcribe


def _has_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None


# Formatos com merge (requerem FFmpeg)
_FORMATS_FFMPEG = {
    "best": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
    "720p": "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]/best[height<=720]",
    "480p": "bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/best[height<=480][ext=mp4]/best[height<=480]",
    "360p": "bestvideo[height<=360][ext=mp4]+bestaudio[ext=m4a]/best[height<=360][ext=mp4]/best[height<=360]",
    "audio": "bestaudio[ext=m4a]/bestaudio",
}

# Formatos que já vêm com áudio embutido (sem FFmpeg)
_FORMATS_NO_FFMPEG = {
    "best": "best[ext=mp4]/best",
    "720p": "best[height<=720][ext=mp4]/best[height<=720]",
    "480p": "best[height<=480][ext=mp4]/best[height<=480]",
    "360p": "best[height<=360][ext=mp4]/best[height<=360]",
    "audio": "bestaudio[ext=m4a]/bestaudio",
}


def _get_format(quality: str) -> str:
    table = _FORMATS_FFMPEG if _has_ffmpeg() else _FORMATS_NO_FFMPEG
    return table[quality]


def fetch_video_info(url: str) -> dict:
    """Busca metadados do vídeo sem fazer download."""
    opts = {"quiet": True, "no_warnings": True, "skip_download": True}
    with yt_dlp.YoutubeDL(opts) as ydl:
        return ydl.extract_info(url, download=False)


def build_ydl_opts(task: DownloadTask) -> dict:
    ffmpeg = _has_ffmpeg()
    is_audio = task.quality == "audio"

    def progress_hook(d: dict) -> None:
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate", 0)
            downloaded = d.get("downloaded_bytes", 0)
            percent = (downloaded / total * 100) if total else 0
            speed = d.get("_speed_str", "").strip()
            eta = d.get("_eta_str", "").strip()
            task.on_progress(percent, f"{percent:.1f}%  •  {speed}  •  ETA {eta}")
        elif d["status"] == "finished":
            task.on_progress(100, "Processando...")

    opts = {
        "outtmpl": f"{task.output_dir}/%(title)s.%(ext)s",
        "format": _get_format(task.quality),
        "progress_hooks": [progress_hook],
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,    
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitleslangs": ["pt"],
        "subtitlesformat": "srt",
    }

    # Conversão para MP3 só é possível com FFmpeg
    if is_audio and ffmpeg:
        opts["postprocessors"] = [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }]

    return opts


def download_video(task: DownloadTask) -> None:
    """Executa o download e, opcionalmente, legendas e transcrição."""
    try:
        with yt_dlp.YoutubeDL(build_ydl_opts(task)) as ydl:
            info = ydl.extract_info(task.url, download=True)
            title = info.get("title", "Desconhecido")
            # Caminho real do arquivo baixado (usado pela transcrição)
            video_path = ydl.prepare_filename(info)

        # --- Fluxo de legendas (executa na mesma thread de background) ---
        subtitle_ok = False
        if task.download_subtitles:
            subtitle_ok = download_subtitles(
                url=task.url,
                output_dir=task.output_dir,
                langs=task.subtitle_langs,
                on_status=lambda msg: task.on_progress(-1, msg),
            )

        # Transcrição: roda se pedido E (legenda não encontrada OU sempre)
        if task.generate_transcription and not subtitle_ok:
            # Resolve extensão real (pode ter mudado após merge do ffmpeg)
            actual_path = video_path if os.path.exists(video_path) else _find_file(task.output_dir, title)
            if actual_path:
                transcribe(
                    video_path=actual_path,
                    output_dir=task.output_dir,
                    model_size=task.transcription_model,
                    language=task.transcription_language,
                    on_status=lambda msg: task.on_progress(-1, msg),
                )

        task.on_complete(title)

    except yt_dlp.utils.DownloadError as e:
        task.on_error(str(e).replace("ERROR: ", ""))
    except Exception as e:
        task.on_error(f"Erro inesperado: {e}")


def _find_file(directory: str, title: str) -> str | None:
    """Localiza o arquivo de vídeo baixado pelo título quando o caminho exato falha."""
    for ext in ("mp4", "mkv", "webm", "m4a", "mp3"):
        candidate = os.path.join(directory, f"{title}.{ext}")
        if os.path.exists(candidate):
            return candidate
    return None
