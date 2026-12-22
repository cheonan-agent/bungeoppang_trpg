# app/llm.py
import logging

import openai
from langchain_core.messages import AIMessage
from langchain_openai import ChatOpenAI
from pydantic import ValidationError

from app.config import MAX_OUTPUT_TOKENS, MODEL_NAME, REASONING_EFFORT
from app.schemas import Action

logger = logging.getLogger(__name__)

# 장면 서술에 쓰는 모델
chat_model = ChatOpenAI(
    model=MODEL_NAME,
    use_responses_api=True,
    reasoning={"effort": REASONING_EFFORT},
    max_tokens=MAX_OUTPUT_TOKENS,
    timeout=30,
    max_retries=2,
)

# 행동 분류에 쓰는 모델. include_raw=True면 원래 응답(토큰 사용량)도 함께 받는다.
action_model = chat_model.with_structured_output(Action, include_raw=True)


class LLMError(Exception):
    """LLM 호출에 실패했을 때"""


async def _invoke(model, messages: list[dict[str, str]]):
    """모델을 부르고, 실패하면 LLMError로 바꾼다."""
    try:
        return await model.ainvoke(messages)
    except openai.AuthenticationError as e:
        logger.error("API 키 인증 실패")
        raise LLMError("API 키를 확인해야 한다") from e
    except (openai.RateLimitError, openai.APITimeoutError, openai.APIConnectionError) as e:
        logger.warning("LLM 일시 오류: %s", type(e).__name__)
        raise LLMError("잠시 후 다시 시도해야 한다") from e
    except openai.APIError as e:
        logger.error("LLM 호출 실패: %s", type(e).__name__)
        raise LLMError("LLM 호출에 실패했다") from e
    except ValidationError as e:
        logger.error("응답이 스키마와 맞지 않는다: %s", e.error_count())
        raise LLMError("응답 형식이 올바르지 않다") from e


def _log_usage(name: str, message: AIMessage) -> None:
    meta = message.usage_metadata or {}
    logger.info("%s 완료 (입력 %d / 출력 %d 토큰)", name, meta.get("input_tokens", 0), meta.get("output_tokens", 0))


async def classify_action(messages: list[dict[str, str]]) -> Action:
    """플레이어의 행동을 Action으로 분류한다."""
    result = await _invoke(action_model, messages)
    _log_usage("행동 분류", result["raw"])
    if result["parsed"] is None:  # 형식에 맞는 답을 받지 못했다 (parsing_error에 이유가 있다)
        logger.warning("행동 분류를 받지 못했다: %s", result["parsing_error"])
        raise LLMError("행동을 분류하지 못했다. 다시 시도해야 한다")
    return result["parsed"]


async def narrate(messages: list[dict[str, str]]) -> str:
    """게임 마스터의 장면 서술을 받는다."""
    message = await _invoke(chat_model, messages)
    _log_usage("장면 서술", message)
    text = message.text.strip()
    if not text:
        logger.warning("빈 서술을 받았다")
        raise LLMError("장면을 받지 못했다. 다시 시도해야 한다")
    return text
