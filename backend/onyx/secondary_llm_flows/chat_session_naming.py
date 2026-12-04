from onyx.chat.llm_step import translate_history_to_llm_format
from onyx.chat.models import ChatMessageSimple
from onyx.configs.constants import MessageType
from onyx.llm.interfaces import LLM
from onyx.llm.models import ReasoningEffort
from onyx.llm.utils import llm_response_to_string
from onyx.prompts.chat_prompts import CHAT_NAMING_REMINDER
from onyx.prompts.chat_prompts import CHAT_NAMING_SYSTEM_PROMPT
from onyx.tracing.flows import LLMFlow
from onyx.tracing.llm_utils import llm_generation_span
from onyx.tracing.llm_utils import record_llm_response
from onyx.utils.logger import setup_logger

logger = setup_logger()

MAX_CHAT_NAME_LENGTH = 80


def chat_session_name_fallback(first_user_message: str) -> str:
    """Keep the sidebar useful when the optional naming model is unavailable."""
    words = first_user_message.split(maxsplit=8)[:8]
    return " ".join(words)[:MAX_CHAT_NAME_LENGTH].rstrip() or "Conversation"


def generate_chat_session_name(
    chat_history: list[ChatMessageSimple],
    llm: LLM,
) -> str:
    system_prompt = ChatMessageSimple(
        message=CHAT_NAMING_SYSTEM_PROMPT,
        token_count=100,
        message_type=MessageType.SYSTEM,
    )

    reminder_prompt = ChatMessageSimple(
        message=CHAT_NAMING_REMINDER,
        token_count=100,
        message_type=MessageType.USER_REMINDER,
    )

    complete_message_history = [system_prompt] + chat_history + [reminder_prompt]

    llm_facing_history = translate_history_to_llm_format(
        complete_message_history, llm.config
    )

    # Call LLM with Braintrust tracing
    with llm_generation_span(
        llm=llm,
        flow=LLMFlow.CHAT_SESSION_NAMING,
        input_messages=llm_facing_history,
    ) as span_generation:
        response = llm.invoke(
            llm_facing_history,
            max_tokens=64,
            timeout_override=15,
            reasoning_effort=ReasoningEffort.OFF,
        )
        record_llm_response(span_generation, response)
        new_name_raw = llm_response_to_string(response)

    new_name = " ".join(new_name_raw.strip().strip('"').split())
    if new_name.casefold() == "new chat":
        return ""
    return new_name[:MAX_CHAT_NAME_LENGTH].rstrip()
