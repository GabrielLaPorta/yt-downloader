import json
import os
from datetime import datetime

HISTORY_FILE = os.path.join(os.path.dirname(__file__), "..", "..", "history.json")


def load_history() -> list[dict]:
    if not os.path.exists(HISTORY_FILE):
        return []
    with open(HISTORY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_to_history(entry: dict) -> None:
    """Adiciona um registro ao histórico de downloads."""
    history = load_history()
    history.insert(0, {**entry, "date": datetime.now().isoformat(timespec="seconds")})
    # Mantém apenas os últimos 100 registros
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history[:100], f, ensure_ascii=False, indent=2)
