"""`@handler(subclasses=True)`: handlers that also run for the notifications that inherit."""

from collections.abc import AsyncIterator, Callable
from typing import Any, Protocol

import pytest
from conftest import MakePackage

from mediary import (
    Concurrent,
    HandlerRegistration,
    InvalidHandler,
    Mediator,
    NotAMessage,
    RuleViolation,
    handler,
    notification,
    request,
)
from mediary.cqrs import Command, Event, command_handler, event, event_handler
from mediary.kinds import HandlerInfo, define_kind


class Base:
    pass


@notification
class Placed(Base):
    pass


@notification
class PlacedAbroad(Placed):
    pass


@event
class Renamed(Event):
    pass


@notification
class Unrelated:
    pass


@pytest.fixture
def log() -> list[str]:
    return []


def recorder(log: list[str], name: str, decorate: Callable[[Any], Any] | None = None) -> Any:
    async def handle(message: Any) -> None:
        log.append(f"{name} {type(message).__name__}")

    handle.__qualname__ = name
    return decorate(handle) if decorate else handle


async def test_it_runs_for_the_class_and_every_subclass(log: list[str]) -> None:
    m = Mediator()
    m.register(Base, recorder(log, "base", handler(subclasses=True)))
    m.register(Placed, recorder(log, "placed", handler(subclasses=True)))
    for message in (Placed(), PlacedAbroad(), Unrelated()):
        await m.publish(message)
    assert log == ["base Placed", "placed Placed", "base PlacedAbroad", "placed PlacedAbroad"]


async def test_other_handlers_still_serve_one_type(log: list[str]) -> None:
    m = Mediator()
    m.register(Placed, recorder(log, "placed"))
    await m.publish(PlacedAbroad())
    assert log == []
    with pytest.raises(NotAMessage):
        m.register(Base, recorder(log, "base"))


@pytest.mark.parametrize("strategy", [None, Concurrent(limit=1)])
async def test_handlers_of_a_message_and_its_bases_run_in_name_order(
    log: list[str], strategy: Concurrent | None
) -> None:
    m = Mediator(publish_strategy=strategy)
    m.register(Placed, recorder(log, "a"))
    m.register(Placed, recorder(log, "c"))
    m.register(Base, recorder(log, "b", handler(subclasses=True)))
    await m.publish(Placed())
    assert log == ["a Placed", "b Placed", "c Placed"]


async def test_a_handler_of_several_bases_runs_once(log: list[str]) -> None:
    m = Mediator()
    audit = recorder(log, "audit", handler(subclasses=True))
    for base in (object, Base, Placed, PlacedAbroad):
        m.register(base, audit)
    await m.publish(PlacedAbroad())
    assert log == ["audit PlacedAbroad"]


async def test_handlers_registered_after_a_publish_run(log: list[str]) -> None:
    m = Mediator()
    await m.publish(Placed())
    m.with_resolver(m.resolver).register(Base, recorder(log, "late", handler(subclasses=True)))
    await m.publish(Placed())
    assert log == ["late Placed"]


async def test_an_event_handler_runs_only_for_events(log: list[str]) -> None:
    m = Mediator()
    m.register(object, recorder(log, "events", event_handler(subclasses=True)))
    m.register(object, recorder(log, "everything", handler(subclasses=True)))
    await m.publish(Renamed())
    await m.publish(Placed())
    assert log == ["events Renamed", "everything Renamed", "everything Placed"]


async def test_base_handlers_are_scanned(make_package: MakePackage) -> None:
    pkg = make_package(
        {
            "handlers.py": """
                from mediary import handler
                from mediary.cqrs import Event, event_handler

                @event_handler(subclasses=True)
                class Audit:
                    async def handle(self, event: Event) -> None:
                        event.audited = True
            """
        }
    )
    m = Mediator()
    m.scan(pkg)
    message = Renamed()
    await m.publish(message)
    assert vars(message) == {"audited": True}


def test_registrations_say_which_handlers_serve_subclasses(log: list[str]) -> None:
    m = Mediator()
    audit = recorder(log, "audit", handler(subclasses=True))
    m.register(Base, audit)
    assert m.registrations().handlers == (HandlerRegistration(Base, audit, subclasses=True),)


@request
class Ask:
    pass


class Shaped(Protocol):
    name: str


@handler(subclasses=True)
async def _yields(message: Base) -> AsyncIterator[int]:
    yield 1


@pytest.mark.parametrize(
    ("base", "decorate", "reason"),
    [
        (Ask, handler(subclasses=True), "only the handlers of notifications"),
        (Command, command_handler(subclasses=True), "only the handlers of notifications"),
        (Shaped, handler(subclasses=True), "not a Protocol"),
    ],
)
def test_it_needs_a_base_class_of_notifications(
    base: type, decorate: Callable[[Any], Any], reason: str, log: list[str]
) -> None:
    with pytest.raises(InvalidHandler, match=reason):
        Mediator().register(base, recorder(log, "invalid", decorate))


def test_a_generator_cannot_handle_notifications() -> None:
    with pytest.raises(InvalidHandler, match="only the handlers of notifications"):
        Mediator().register(Base, _yields)


def _must_be_named(info: HandlerInfo) -> str | None:
    return None if info.handler.__qualname__.startswith("on_") else "its name must start with on_"


ruled = define_kind("ruled_notice", dispatch="publish", rules=[_must_be_named])


@ruled
class Ruled(Base):
    pass


async def test_the_rules_of_a_subclass_apply(log: list[str]) -> None:
    m = Mediator()
    m.register(Base, recorder(log, "on_base", handler(subclasses=True)))
    await m.publish(Ruled())
    assert log == ["on_base Ruled"]
    m.register(Base, recorder(log, "base", handler(subclasses=True)))
    with pytest.raises(RuleViolation, match="must start with on_") as exc:
        await m.publish(Ruled())
    assert exc.value.message_type is Ruled
