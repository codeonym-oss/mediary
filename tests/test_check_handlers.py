"""`Mediator.check_handlers`: every scanned message that is sent or streamed has a handler."""

import importlib
from typing import Any

import pytest
from conftest import MakePackage

from mediary import Mediator, MissingHandlers, ScanError
from mediary.testing import RecordingMediator

MESSAGES = """
    from mediary import notification, request, stream_request
    from mediary.cqrs import command, event, query, stream_query

    @request
    class Ask: pass

    @stream_request
    class Export: pass

    @command
    class Rename: pass

    @query
    class Find: pass

    @stream_query
    class List: pass

    @notification
    class Happened: pass

    @event
    class Renamed: pass
"""

ASK = """
    from mediary import handler
    from .messages import Ask

    @handler
    async def ask(request: Ask) -> str:
        return "answer"
"""


async def answer(request: Any) -> str:
    return "answer"


def names(error: MissingHandlers) -> list[str]:
    return [message_type.__name__ for message_type in error.message_types]


def test_it_names_every_message_without_a_handler(make_package: MakePackage) -> None:
    pkg = make_package({"messages.py": MESSAGES, "handlers.py": ASK})
    m = Mediator()
    m.scan(pkg)
    with pytest.raises(MissingHandlers, match=r"4 message\(s\) have no handler") as exc:
        m.check_handlers()
    assert names(exc.value) == ["Export", "Find", "List", "Rename"]
    assert f"\n  - {pkg}.messages.Export\n" in str(exc.value)
    assert isinstance(exc.value, LookupError)


def test_it_passes_once_every_message_has_a_handler(make_package: MakePackage) -> None:
    pkg = make_package({"messages.py": "from mediary import request\n\n@request\nclass Ask: pass"})
    m = Mediator()
    m.check_handlers()  # nothing scanned, nothing missing
    m.scan(pkg)
    with pytest.raises(MissingHandlers):
        m.check_handlers()
    m.register(importlib.import_module(f"{pkg}.messages").Ask, answer)
    m.check_handlers()


def test_handlers_may_come_from_a_later_scan(make_package: MakePackage) -> None:
    messages = make_package(
        {"messages.py": "from mediary import request\n\n@request\nclass Ask: pass"}
    )
    handlers = make_package({"handlers.py": ASK.replace(".messages", f"{messages}.messages")})
    m = Mediator()
    m.scan(messages)
    m.scan(handlers)
    m.check_handlers()


def test_a_failed_scan_adds_nothing_to_check(make_package: MakePackage) -> None:
    pkg = make_package({"messages.py": MESSAGES, "broken.py": "raise ValueError"})
    m = Mediator()
    with pytest.raises(ScanError):
        m.scan(pkg)
    m.check_handlers()


def test_views_share_what_was_scanned(make_package: MakePackage) -> None:
    pkg = make_package({"messages.py": MESSAGES})
    m = Mediator()
    view = m.with_resolver(m.resolver)
    m.scan(pkg)
    with pytest.raises(MissingHandlers):
        view.check_handlers()


def test_a_stub_counts_as_a_handler(make_package: MakePackage) -> None:
    pkg = make_package({"messages.py": MESSAGES, "handlers.py": ASK})
    messages = importlib.import_module(f"{pkg}.messages")
    m = RecordingMediator()
    m.scan(pkg)
    m.stub(messages.Export, [1])
    m.stub(messages.Find, "found")
    with pytest.raises(MissingHandlers) as exc:
        m.check_handlers()
    assert names(exc.value) == ["List", "Rename"]
