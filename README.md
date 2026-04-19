# YT Downloader

Aplicação desktop para baixar vídeos do YouTube usando **yt-dlp** e **Tkinter**.

## Estrutura

```
yt-downloader/
├── main.py
├── requirements.txt
├── yt_downloader.spec
└── src/
    ├── services/
    │   ├── downloader.py      # Lógica de download (yt-dlp)
    │   ├── queue_manager.py   # Fila de downloads em background
    │   └── models.py          # Dataclass DownloadTask
    ├── ui/
    │   ├── main_window.py     # Janela principal
    │   ├── thumbnail.py       # Widget de thumbnail assíncrono
    │   └── queue_panel.py     # Painel lateral de fila/histórico
    └── utils/
        ├── validators.py      # Validação de URL
        └── history.py         # Persistência do histórico (JSON)
```

## Pré-requisitos

- Python 3.11+
- [FFmpeg](https://ffmpeg.org/download.html) instalado e no PATH (necessário para mesclar vídeo+áudio e converter para MP3)

### Instalar FFmpeg no Windows (via winget)
```bash
winget install ffmpeg
```

## Rodando localmente

```bash
# 1. Clone ou entre na pasta do projeto
cd yt-downloader

# 2. Crie e ative o ambiente virtual
python -m venv .venv
.venv\Scripts\activate      # Windows
# source .venv/bin/activate  # Linux/macOS

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Execute
python main.py
```

## Gerando o executável (.exe)

```bash
# Instale o PyInstaller
pip install pyinstaller

# Gere o executável usando o spec já configurado
pyinstaller yt_downloader.spec
```

O executável será gerado em `dist/YTDownloader.exe`.

> **Nota:** O FFmpeg precisa estar no PATH da máquina onde o `.exe` for executado,
> ou você pode incluí-lo nos `binaries` do `.spec` para um executável totalmente portátil.

## Funcionalidades

| Feature | Status |
|---|---|
| Download de vídeo (MP4) | ✅ |
| Download somente áudio (MP3) | ✅ |
| Seleção de qualidade (best / 720p / 480p / 360p) | ✅ |
| Barra de progresso em tempo real | ✅ |
| Thumbnail do vídeo | ✅ |
| Fila de múltiplos downloads | ✅ |
| Histórico salvo em `history.json` | ✅ |
| Validação de URL | ✅ |
| Tratamento de erros | ✅ |
