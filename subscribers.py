"""
Список чатов, куда нужно слать сводку расходов в конце дня.

Простое файловое хранилище (JSON) — для персонального/семейного бота
этого достаточно. При желании переноса на несколько серверов лучше
заменить на строку в самой Google-таблице или на Redis.
"""
import json
import os
from typing import List

from config import SUBSCRIBERS_FILE


def _load() -> List[int]:
    if not os.path.exists(SUBSCRIBERS_FILE):
        return []
    with open(SUBSCRIBERS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save(chat_ids: List[int]) -> None:
    with open(SUBSCRIBERS_FILE, "w", encoding="utf-8") as f:
        json.dump(chat_ids, f)


def add_subscriber(chat_id: int) -> None:
    chat_ids = _load()
    if chat_id not in chat_ids:
        chat_ids.append(chat_id)
        _save(chat_ids)


def get_subscribers() -> List[int]:
    return _load()
