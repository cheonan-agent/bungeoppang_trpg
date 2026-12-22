import random

RESULTS = ["실패", "대가 있는 성공", "성공", "대성공"]


def roll(number: int, kind: str, prepared: bool = False, expert: bool = False,
         rng: random.Random | None = None) -> dict:
    """kind: 'lasers'(숫자보다 낮으면 성공) 또는 'feelings'(높으면 성공)."""
    if number not in (2, 3, 4, 5):
        raise ValueError("숫자는 2~5")
    if kind not in ("lasers", "feelings"):
        raise ValueError("kind는 lasers 또는 feelings")
    rng = rng or random.Random()
    dice = [rng.randint(1, 6) for _ in range(1 + prepared + expert)]
    exact = dice.count(number)
    if kind == "lasers":
        success = exact + sum(d < number for d in dice)
    else:
        success = exact + sum(d > number for d in dice)
    return {"dice": dice, "success": success, "result": RESULTS[success],
            "laser_feelings": exact > 0}
