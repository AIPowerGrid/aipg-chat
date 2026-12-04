# SPDX-License-Identifier: AGPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 AI Power Grid
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import Session

from onyx.db.chat import get_chat_session_by_id
from onyx.db.models import ChatSession


@pytest.mark.parametrize("for_update", [False, True])
def test_chat_lookup_preserves_owner_filter_with_optional_lock(
    for_update: bool,
) -> None:
    user_id = uuid4()
    chat_id = uuid4()
    chat = ChatSession(id=chat_id, user_id=user_id, description="", deleted=False)
    db = MagicMock(spec=Session)
    db.execute.return_value.scalar_one_or_none.return_value = chat
    assert get_chat_session_by_id(chat_id, user_id, db, for_update=for_update) is chat
    query = db.execute.call_args.args[0]
    sql = str(
        query.compile(
            dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}
        )
    )
    assert str(user_id) in sql
    assert str(chat_id) in sql
    assert ("FOR UPDATE" in sql) is for_update


def test_locked_lookup_still_rejects_missing_or_foreign_session() -> None:
    db = MagicMock(spec=Session)
    db.execute.return_value.scalar_one_or_none.return_value = None
    with pytest.raises(ValueError, match="Invalid Chat Session ID"):
        get_chat_session_by_id(uuid4(), uuid4(), db, for_update=True)
