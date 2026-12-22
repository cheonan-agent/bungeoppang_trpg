# app/game.py
import copy
import random

import openai

from app.config import GAME, HISTORY_TURNS, LORE_DIR, SYSTEM_PROMPT, TOP_K
from app.dice import roll
from app.llm import LLMError, classify_action, narrate
from app.lore import load_sections, unlock_filter
from app.prompts import load_prompt
from app.rag.store import get_vectorstore

SECTIONS = load_sections(LORE_DIR)


def find_clues(state: dict, kind: str) -> list[str]:
    """지금 장소에서 이 kind로 성공했을 때 새로 얻는 단서"""
    return [
        name
        for name, clue in GAME["clues"].items()
        if name not in state["clues"] and clue["place"] == state["place"] and clue["kind"] == kind
    ]


def is_ending(state: dict) -> bool:
    return set(GAME["ending_requires"]) <= set(state["clues"])


def apply_action(state: dict, action, rng: random.Random | None = None) -> dict:
    """이동 → 판정 → 단서와 실패 횟수 순서로 state를 고치고, 이번 턴의 결과를 돌려준다."""
    if action.move_to:
        state["place"] = action.move_to

    result = {"roll": None, "new_clues": [], "velvet_arrives": False}
    if action.risky:
        result["roll"] = roll(state["number"], action.kind, rng=rng)
        if result["roll"]["success"] >= 1:
            result["new_clues"] = find_clues(state, action.kind)
            state["clues"] += result["new_clues"]
        elif state["failures"] < GAME["max_failures"]:
            state["failures"] += 1
            result["velvet_arrives"] = state["failures"] == GAME["max_failures"]
    result["ending"] = is_ending(state)
    return result


def find_lore(state: dict, player_input: str, result: dict) -> list[str]:
    """이번 턴에 GM에게 줄 자료. 새 단서와 엔딩은 검색에서 빠질 수 있어 코드가 직접 넣는다."""
    must = result["new_clues"] + (["ending"] if result["ending"] else [])
    texts = [s["text"] for s in SECTIONS if s["metadata"]["unlock"] in must]
    try:
        docs = get_vectorstore().similarity_search(
            f"{state['place']}: {player_input}", k=TOP_K, filter=unlock_filter(state["clues"], result["ending"])
        )
    except openai.OpenAIError as e:
        raise LLMError("자료를 검색하지 못했다. 잠시 후 다시 시도해야 한다") from e
    return texts + [d.page_content for d in docs if d.page_content not in texts]


def describe_turn(state: dict, player_input: str, result: dict, lore: list[str]) -> str:
    """GM에게 보낼 이번 턴의 내용. game.json의 how는 정답이라 넣지 않는다."""

    def titles(clues):
        return ", ".join(s["metadata"]["title"] for s in SECTIONS if s["metadata"]["unlock"] in clues) or "없음"

    dice = result["roll"]
    lines = [
        "[상태]",
        f"현재 위치: {state['place']}",
        f"얻은 단서: {titles(state['clues'])}",
        f"실패 횟수: {state['failures']}/{GAME['max_failures']}",
        "",
        "[판정]",
        f"{dice['result']} (주사위 {dice['dice']})" if dice else "주사위를 굴리지 않는 행동",
    ]
    if dice and dice["laser_feelings"]:
        lines.append("레이저 필링: 플레이어는 GM에게 질문 하나를 할 수 있다고 알려 준다.")
    if result["new_clues"]:
        lines.append(f"이번에 얻은 단서: {titles(result['new_clues'])}. [자료]의 해당 내용을 장면에서 밝힌다.")
    if result["velvet_arrives"]:
        lines.append("지금 벨벳 부인이 도착한다.")
    elif state["failures"] >= GAME["max_failures"]:
        lines.append("벨벳 부인이 이미 도착해 있다.")
    if result["ending"]:
        lines.append("단서를 모두 모았다. 마지막 선택으로 이끈다.")
    return "\n".join([*lines, "", "[자료]", "\n\n".join(lore), "", "[플레이어 행동]", player_input])


async def play_turn(state: dict, player_input: str, rng: random.Random | None = None) -> tuple[dict, str, dict]:
    """한 턴을 진행하고 (새 상태, 장면, 이번 턴의 결과)를 돌려준다. 도중에 실패하면 원래 state는 그대로다."""
    state = copy.deepcopy(state)
    history = state["messages"][-HISTORY_TURNS * 2 :] if HISTORY_TURNS > 0 else []

    prompt = load_prompt("action", place=state["place"], places=", ".join(GAME["places"]))
    action = await classify_action(
        [{"role": "system", "content": prompt}, *history[-2:], {"role": "user", "content": player_input}]
    )
    result = apply_action(state, action, rng)
    lore = find_lore(state, player_input, result)
    scene = await narrate(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            *history,
            {"role": "user", "content": describe_turn(state, player_input, result, lore)},
        ]
    )
    state["messages"] += [{"role": "user", "content": player_input}, {"role": "assistant", "content": scene}]
    return state, scene, result
