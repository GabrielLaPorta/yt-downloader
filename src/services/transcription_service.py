import os
import shutil
import subprocess
from pathlib import Path
from typing import Callable

# faster-whisper é importado sob demanda para não travar a inicialização
# caso o usuário não tenha instalado
try:
    from faster_whisper import WhisperModel
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False

WHISPER_MODELS = ["tiny", "base", "small"]
_WAV_SAMPLE_RATE = 16000  # Taxa exigida pelo Whisper


def is_available() -> bool:
    return WHISPER_AVAILABLE and shutil.which("ffmpeg") is not None


def _extract_audio_wav(video_path: str, wav_path: str) -> None:
    """Extrai áudio do vídeo e converte para WAV mono 16kHz via ffmpeg."""
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", video_path,
            "-ar", str(_WAV_SAMPLE_RATE),
            "-ac", "1",          # Mono
            "-vn",               # Sem vídeo
            wav_path,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def _segments_to_srt(segments) -> str:
    """Converte segmentos do Whisper para formato SRT."""
    def fmt_time(seconds: float) -> str:
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        ms = int((seconds % 1) * 1000)
        return f"{h:02}:{m:02}:{s:02},{ms:03}"

    lines = []
    for i, seg in enumerate(segments, start=1):
        lines.append(str(i))
        lines.append(f"{fmt_time(seg.start)} --> {fmt_time(seg.end)}")
        lines.append(seg.text.strip())
        lines.append("")
    return "\n".join(lines)


def transcribe(
    video_path: str,
    output_dir: str,
    model_size: str,
    language: str | None,
    on_status: Callable[[str], None],
) -> None:
    """
    Transcreve o áudio de um vídeo usando faster-whisper.

    Gera dois arquivos com o mesmo nome base do vídeo:
      - <titulo>.txt  — texto puro
      - <titulo>.srt  — legenda com timestamps

    Parâmetros:
        video_path  — caminho completo do arquivo de vídeo baixado
        output_dir  — diretório onde salvar os arquivos gerados
        model_size  — "tiny" | "base" | "small"
        language    — código ISO (ex: "pt", "en") ou None para detecção automática
        on_status   — callback para atualizar a UI
    """
    if not WHISPER_AVAILABLE:
        on_status("❌ faster-whisper não instalado")
        return
    if not shutil.which("ffmpeg"):
        on_status("❌ FFmpeg necessário para transcrição")
        return

    stem = Path(video_path).stem
    wav_path = os.path.join(output_dir, f"{stem}_tmp.wav")
    txt_path = os.path.join(output_dir, f"{stem}.txt")
    srt_path = os.path.join(output_dir, f"{stem}.srt")

    try:
        on_status("Extraindo áudio para transcrição...")
        _extract_audio_wav(video_path, wav_path)

        on_status(f"Carregando modelo Whisper ({model_size})...")
        # device="cpu" garante compatibilidade universal; compute_type="int8" reduz RAM
        model = WhisperModel(model_size, device="cpu", compute_type="int8")

        on_status("Gerando transcrição...")
        segments, info = model.transcribe(
            wav_path,
            language=language if language != "auto" else None,
            beam_size=5,
        )
        # `segments` é um gerador — materializa para reutilizar
        segments = list(segments)

        # Salva .txt
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write("\n".join(seg.text.strip() for seg in segments))

        # Salva .srt
        with open(srt_path, "w", encoding="utf-8") as f:
            f.write(_segments_to_srt(segments))

        on_status("Transcrição concluída ✅")

    except subprocess.CalledProcessError:
        on_status("❌ Falha ao extrair áudio (ffmpeg)")
    except Exception as e:
        on_status(f"❌ Erro na transcrição: {e}")
    finally:
        # Remove o WAV temporário independente do resultado
        if os.path.exists(wav_path):
            os.remove(wav_path)
