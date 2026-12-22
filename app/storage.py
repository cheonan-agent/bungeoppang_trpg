# app/storage.py
import json

from app.config import BASE_DIR, GAME

DATA_DIR = BASE_DIR / "data" / "conversations"


def _path(session_id: str):
    return DATA_DIR / f"{session_id}.json"


def new_game(number: int) -> dict:
    """새 게임의 처음 상태. number는 플레이어가 고른 숫자(2~5)다."""
    if number not in (2, 3, 4, 5):
        raise ValueError("숫자는 2~5")
    return {
        "number": number,
        "place": GAME["start_place"],
        "clues": [],
        "failures": 0,
        "messages": [],  # {"role": ..., "content": ...} 목록
    }


def save_game(session_id: str, state: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(_path(session_id), "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def load_game(session_id: str) -> dict | None:
    """저장된 게임을 불러온다. 없으면 None."""
    path = _path(session_id)
    if not path.exists():
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)
