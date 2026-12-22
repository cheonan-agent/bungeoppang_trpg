# app/config.py
import json
import os
from pathlib import Path

from app.prompts import load_prompt

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent.parent

# LLM
MODEL_NAME = os.getenv("MODEL_NAME", "gpt-6-luna")
REASONING_EFFORT = os.getenv("REASONING_EFFORT", "none")
MAX_OUTPUT_TOKENS = int(os.getenv("MAX_OUTPUT_TOKENS", "800"))
SYSTEM_PROMPT = load_prompt("gm")
HISTORY_TURNS = int(os.getenv("HISTORY_TURNS", "6"))  # LLM에 보낼 최근 턴 수

# 자료 검색
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
LORE_DIR = BASE_DIR / "data" / "lore"
VECTORDB_DIR = str(BASE_DIR / "data" / "vectordb")
TOP_K = int(os.getenv("TOP_K", "3"))

# 게임 규칙: 시작 장소, 장소 목록, 단서, 실패 한도
GAME = json.loads((BASE_DIR / "data" / "game.json").read_text(encoding="utf-8"))
