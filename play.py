# play.py — 터미널에서 플레이한다: uv run python play.py
import asyncio

from app.config import GAME
from app.game import SECTIONS, play_turn
from app.llm import LLMError
from app.storage import load_game, new_game, save_game

SESSION_ID = "default"

OPENING = """변두리 누룽지 성단을 도는 낡은 배달선 붕어빵호. 오늘도 히터가 꺼져 선내가 쌀쌀하다.
어젯밤 마지막 배달 상자를 점검하러 간 오단추 선장이 사라졌다. 의뢰인 벨벳 부인은 배달을 기다리고 있다.
당신은 조종실에 서 있다. 평소 수다스럽던 항해 AI 길눈이가 오늘따라 조용하다. 어떻게 할래?"""

HELP = "명령: /상태  /도움  /끝   (그 밖의 입력은 모두 행동으로 처리한다)"


def choose_number() -> int:
    print("2~5 중 숫자 하나를 고르세요. 높을수록 논리·기술에, 낮을수록 공감·교감에 강합니다.")
    while True:
        text = input("숫자> ").strip()
        if text in ("2", "3", "4", "5"):
            return int(text)
        print("2, 3, 4, 5 중 하나를 입력하세요.")


def start_game() -> dict:
    """저장된 게임을 이어 하거나 새로 시작한다."""
    state = load_game(SESSION_ID)
    if state:
        answer = input("저장된 게임이 있습니다. 이어서 할까요? (n을 입력하면 새 게임이 덮어씁니다) [Y/n] ")
        if answer.strip().lower() not in ("n", "no", "ㅜ"):  # ㅜ는 한글 자판에서 누른 n
            return state
    state = new_game(choose_number())
    state["messages"].append({"role": "assistant", "content": OPENING})
    save_game(SESSION_ID, state)
    return state


def clue_titles(clues: list[str]) -> str:
    return ", ".join(s["metadata"]["title"] for s in SECTIONS if s["metadata"]["unlock"] in clues) or "없음"


def show_state(state: dict) -> None:
    print(
        f"[내 숫자 {state['number']} | 위치 {state['place']} | "
        f"단서 {clue_titles(state['clues'])} | 실패 {state['failures']}/{GAME['max_failures']}]"
    )


def show_result(result: dict) -> None:
    dice = result["roll"]
    if dice:
        print(f"🎲 {dice['dice']} → {dice['result']}")
        if dice["laser_feelings"]:
            print("✨ 레이저 필링! GM에게 질문 하나를 할 수 있다.")
    if result["new_clues"]:
        print(f"🔎 새 단서: {clue_titles(result['new_clues'])}")


async def main() -> None:
    state = start_game()
    print(f"\n{state['messages'][-1]['content']}\n")
    show_state(state)
    print(HELP)

    while True:
        text = input("\n> ").strip()
        if not text:
            continue
        if text == "/끝":
            break
        if text == "/상태":
            show_state(state)
            continue
        if text.startswith("/"):
            print(HELP)
            continue

        try:
            state, scene, result = await play_turn(state, text)
        except LLMError as e:
            print(f"⚠ {e} (상태는 그대로입니다)")
            continue
        save_game(SESSION_ID, state)
        show_result(result)
        print(f"\n{scene}\n")
        show_state(state)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, EOFError):
        pass
    print("\n게임을 마칩니다. 진행 상황은 매 턴 저장됩니다.")
