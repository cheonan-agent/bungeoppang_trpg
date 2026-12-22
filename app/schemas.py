# app/schemas.py
from typing import Literal

from pydantic import BaseModel, Field

Place = Literal["조종실", "화물칸", "정비실", "선장실", "주방"]  # data/game.json의 places와 같아야 한다


class Action(BaseModel):
    """플레이어가 입력한 행동의 분류"""

    reason: str = Field(description="분류 이유 한 문장")
    kind: Literal["lasers", "feelings"] = Field(description="논리·기술이면 lasers, 감정·교감이면 feelings")
    risky: bool = Field(description="실패할 수 있어 주사위가 필요하면 true")
    move_to: Place | None = Field(description="이동할 장소. 없으면 null")
