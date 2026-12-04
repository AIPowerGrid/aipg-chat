# SPDX-License-Identifier: AGPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 AI Power Grid
"""Naming endpoint regressions; all provider and database effects are mocked."""

from collections.abc import Iterator
from contextlib import contextmanager
from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import openai
import pytest
from fastapi import Request
from sqlalchemy.orm import Session

from onyx.chat.models import ChatMessageSimple
from onyx.configs.constants import MessageType
from onyx.db.models import ChatSession
from onyx.db.models import User
from onyx.error_handling.error_codes import OnyxErrorCode
from onyx.error_handling.exceptions import OnyxError
from onyx.llm.aipg.identity_assertion import GridIdentityError
from onyx.server.query_and_chat import chat_backend
from onyx.server.query_and_chat.models import ChatRenameRequest


@pytest.fixture
def naming(monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    user = User(id=uuid4())
    chat = ChatSession(id=uuid4(), user_id=user.id, description="")
    db_session = MagicMock(spec=Session)
    active_sessions = []

    @contextmanager
    def session_scope() -> Iterator[MagicMock]:
        active_sessions.append(db_session)
        try:
            yield db_session
        finally:
            active_sessions.pop()

    get_chat = MagicMock(return_value=chat)
    history = MagicMock(
        return_value=[
            ChatMessageSimple(
                message="Help me optimize PostgreSQL queries for my app",
                message_type=MessageType.USER,
                token_count=12,
            ),
            ChatMessageSimple(
                message="Start with an execution plan.",
                message_type=MessageType.ASSISTANT,
                token_count=8,
            ),
        ]
    )
    llm = MagicMock()
    llm.config.api_key = "synthetic-naming-key"
    factory = MagicMock(return_value=llm)
    generate = MagicMock(return_value="PostgreSQL Query Optimization")
    update = MagicMock()
    usage = MagicMock()
    monkeypatch.setattr(chat_backend, "get_session_with_current_tenant", session_scope)
    monkeypatch.setattr(chat_backend, "get_chat_session_by_id", get_chat)
    monkeypatch.setattr(chat_backend, "create_chat_history_chain", history)
    monkeypatch.setattr(chat_backend, "get_default_llm", factory)
    monkeypatch.setattr(chat_backend, "get_llm_token_counter", lambda _llm: len)
    monkeypatch.setattr(chat_backend, "generate_chat_session_name", generate)
    monkeypatch.setattr(chat_backend, "update_chat_session", update)
    monkeypatch.setattr(chat_backend, "check_llm_cost_limit_for_provider", usage)
    monkeypatch.setattr(chat_backend, "get_current_tenant_id", lambda: "test-tenant")
    monkeypatch.setattr(
        chat_backend, "ensure_trace", lambda *_args, **_kwargs: nullcontext()
    )
    request = Request({"type": "http", "headers": []})

    def run(name: str | None = None):
        return chat_backend.rename_chat_session(
            ChatRenameRequest(chat_session_id=chat.id, name=name), request, user
        )

    return SimpleNamespace(
        user=user,
        chat=chat,
        db=db_session,
        active_sessions=active_sessions,
        get_chat=get_chat,
        history=history,
        factory=factory,
        generate=generate,
        update=update,
        usage=usage,
        run=run,
    )


def test_names_with_signed_in_identity_and_no_open_db_connection(naming) -> None:
    def generate(**_kwargs):
        assert naming.active_sessions == []
        naming.get_chat.assert_any_call(
            chat_session_id=naming.chat.id, user_id=naming.user.id, db_session=naming.db
        )
        return "PostgreSQL Query Optimization"

    naming.generate.side_effect = generate
    assert naming.run().new_name == "PostgreSQL Query Optimization"
    assert naming.factory.call_args.kwargs["user"] is naming.user
    assert naming.factory.call_args.kwargs["timeout"] == 15
    naming.update.assert_called_once_with(
        db_session=naming.db,
        user_id=naming.user.id,
        chat_session_id=naming.chat.id,
        description="PostgreSQL Query Optimization",
    )
    assert naming.get_chat.call_args.kwargs["for_update"] is True


@pytest.mark.parametrize(
    "error",
    [
        openai.OpenAIError("insufficient credits; secret-upstream-content"),
        GridIdentityError("secret-upstream-content"),
        ValueError("No default LLM model found"),
        OnyxError(OnyxErrorCode.RATE_LIMITED),
    ],
)
def test_provider_failures_save_context_fallback_without_retry(
    naming, error, caplog
) -> None:
    naming.generate.side_effect = error
    result = naming.run()
    assert result.new_name == "Help me optimize PostgreSQL queries for my app"
    assert naming.generate.call_count == 1
    assert naming.update.call_args.kwargs["description"] == result.new_name
    assert "secret-upstream-content" not in caplog.text


def test_factory_failure_also_saves_free_fallback(naming) -> None:
    naming.factory.side_effect = ValueError("No default LLM model found")
    assert naming.run().new_name == "Help me optimize PostgreSQL queries for my app"
    naming.generate.assert_not_called()


def test_blank_model_output_uses_first_prompt(naming) -> None:
    naming.generate.return_value = ""
    assert naming.run().new_name == "Help me optimize PostgreSQL queries for my app"


def test_other_owners_rejected_before_history_or_llm(naming) -> None:
    naming.get_chat.side_effect = ValueError("Invalid Chat Session ID provided")
    with pytest.raises(OnyxError) as error:
        naming.run()
    assert error.value.error_code is OnyxErrorCode.SESSION_NOT_FOUND
    naming.history.assert_not_called()
    naming.factory.assert_not_called()
    naming.update.assert_not_called()


def test_existing_title_does_not_spend_on_naming(naming) -> None:
    naming.chat.description = "My chosen title"
    assert naming.run().new_name == "My chosen title"
    naming.factory.assert_not_called()
    naming.history.assert_not_called()
    naming.update.assert_not_called()


def test_manual_name_does_not_invoke_model(naming) -> None:
    assert naming.run("Manual title").new_name == "Manual title"
    naming.factory.assert_not_called()
    naming.history.assert_not_called()
    assert naming.update.call_args.kwargs["description"] == "Manual title"


def test_manual_rename_during_generation_is_preserved(naming) -> None:
    renamed = ChatSession(
        id=naming.chat.id, user_id=naming.user.id, description="Manual title"
    )
    naming.get_chat.side_effect = [naming.chat, renamed]
    assert naming.run().new_name == "Manual title"
    assert naming.get_chat.call_args.kwargs["for_update"] is True
    naming.update.assert_not_called()


def test_empty_chat_stays_unnamed_until_first_message(naming) -> None:
    naming.history.return_value = []
    assert naming.run().new_name == ""
    naming.factory.assert_not_called()
    naming.update.assert_not_called()


def test_long_prompt_still_names_chat_when_llm_history_drops_it(naming) -> None:
    naming.history.return_value[0].token_count = 4000
    naming.generate.side_effect = openai.OpenAIError("insufficient credits")
    assert naming.run().new_name == "Help me optimize PostgreSQL queries for my app"
