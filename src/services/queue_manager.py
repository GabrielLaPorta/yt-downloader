import threading
from queue import Queue, Empty
from .downloader import download_video
from .models import DownloadTask


class DownloadQueue:
    """Gerencia uma fila de downloads sequenciais em background."""

    def __init__(self) -> None:
        self._queue: Queue[DownloadTask] = Queue()
        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()

    def add(self, task: DownloadTask) -> None:
        self._queue.put(task)

    def _worker(self) -> None:
        while True:
            try:
                task = self._queue.get(timeout=1)
                download_video(task)
                self._queue.task_done()
            except Empty:
                continue
