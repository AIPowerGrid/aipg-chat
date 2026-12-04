# SPDX-License-Identifier: AGPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 AI Power Grid
from contextlib import nullcontext
from unittest.mock import MagicMock

import pytest

from onyx.chat.models import ChatMessageSimple
from onyx.configs.constants import MessageType
from onyx.llm.models import ReasoningEffort
from onyx.secondary_llm_flows import chat_session_naming


@pytest.mark.parametrize(
    "message,expected",
    [
        ("Help me optimize PostgreSQL queries", "Help me optimize PostgreSQL queries"),
        ("  Newlines\n\tand  spaces  ", "Newlines and spaces"),
        ("", "Conversation"),
        ("\n\t", "Conversation"),
        (
            "one two three four five six seven eight nine",
            "one two three four five six seven eight",
        ),
    ],
)
def test_context_fallback(message: str, expected: str) -> None:
    assert chat_session_naming.chat_session_name_fallback(message) == expected


def test_fallback_caps_long_unbroken_text() -> None:
    assert len(chat_session_naming.chat_session_name_fallback("x" * 5000)) == 80


@pytest.mark.parametrize(
    "raw,expected",
    [
        ('  "Useful\ncontextual title"  ', "Useful contextual title"),
        ("\n  ", ""),
        ("New Chat", ""),
        ("x" * 150, "x" * 80),
    ],
)
def test_generated_title_is_bounded_and_request_is_small(
    monkeypatch, raw, expected
) -> None:
    llm = MagicMock()
    history = [
        ChatMessageSimple(
            message="Explain databases", token_count=3, message_type=MessageType.USER
        )
    ]
    monkeypatch.setattr(
        chat_session_naming,
        "translate_history_to_llm_format",
        lambda *_args: "naming-prompt",
    )
    monkeypatch.setattr(
        chat_session_naming, "llm_generation_span", lambda **_kwargs: nullcontext()
    )
    monkeypatch.setattr(chat_session_naming, "record_llm_response", lambda *_args: None)
    monkeypatch.setattr(
        chat_session_naming, "llm_response_to_string", lambda _response: raw
    )
    assert chat_session_naming.generate_chat_session_name(history, llm) == expected
    llm.invoke.assert_called_once_with(
        "naming-prompt",
        max_tokens=64,
        timeout_override=15,
        reasoning_effort=ReasoningEffort.OFF,
    )
