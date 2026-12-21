"""Behaviors with `per_handler=True`: around each handler of a notification, not its publish."""

from collections.abc import AsyncIterator, Sequence
from typing import Any

import anyio
import pytest
from conftest import MakePackage

from mediary import (
    Concurrent,
    HandlerTimeout,
    Mediator,
    Next,
    NextStream,
    NotificationCall,
    PublishStrategy,
    Returns,
    Sequential,
    TransientError,
    Yields,
    behavior,
    notification,
    request,
    stream_request,
)
from mediary.behaviors import RetryBehavior, TimeoutBehavior
from mediary.cqrs import event, event_behavior


@notification
class Happened:
    pass


@event
class Renamed:
    pass


@request
class Ask(Returns[str]):
    pass


@stream_request
class Count(Yields[int]):
    pass


@pytest.fixture
def log() -> list[str]:
    return []


def recorder(log: list[str], name: str, failures: int = 0) -> Any:
    async def handle(message: Any) -> None:
        log.append(name)
        if log.count(name) <= failures:
            raise TransientError(name)

    handle.__qualname__ = name
    return handle


def around(log: list[str], name: str) -> Any:
    async def wrap(message: object, next: Next[Any]) -> Any:
        log.append(f"{name}(")
        try:
            return await next()
        finally:
            log.append(f"){name}")

    wrap.__qualname__ = name
    return wrap


def subscribed(*handlers: Any, strategy: PublishStrategy | None = None) -> Mediator:
    m = Mediator(publish_strategy=strategy)
    for handle in handlers:
        m.register(Happened, handle)
    return m


async def test_it_wraps_each_handler_inside_the_behaviors_of_the_publish(log: list[str]) -> None:
    m = subscribed(recorder(log, "a"), recorder(log, "b"))
    m.use(around(log, "inner"), per_handler=True, order=2)
    m.use(around(log, "outer"), per_handler=True, order=1)
    m.use(around(log, "publish"), order=99)
    await m.publish(Happened())
    each = "outer( inner( {} )inner )outer"
    assert " ".join(log) == f"publish( {each.format('a')} {each.format('b')} )publish"


@pytest.mark.parametrize("strategy", [Sequential(), Concurrent(), Concurrent(limit=1)])
async def test_a_retry_runs_only_the_handler_that_failed(
    log: list[str], strategy: PublishStrategy
) -> None:
    m = subscribed(recorder(log, "a"), recorder(log, "b", failures=2), strategy=strategy)
    m.use(RetryBehavior(base_delay=0), per_handler=True)
    await m.publish(Happened())
    assert sorted(log) == ["a", "b", "b", "b"]


async def test_retries_that_run_out_fail_that_handler_alone(log: list[str]) -> None:
    m = subscribed(recorder(log, "a", failures=9), recorder(log, "b"), strategy=Concurrent(limit=1))
    m.use(RetryBehavior(base_delay=0, max_retries=1), per_handler=True)
    with pytest.raises(ExceptionGroup) as exc:
        await m.publish(Happened())
    assert [type(error) for error in exc.value.exceptions] == [TransientError]
    assert log == ["a", "a", "b"]


async def test_a_timeout_limits_each_handler(log: list[str]) -> None:
    async def slow(message: Happened) -> None:
        await anyio.sleep(5)

    m = subscribed(slow, recorder(log, "quick"), strategy=Concurrent())
    m.use(TimeoutBehavior(0.02), per_handler=True)
    with pytest.raises(ExceptionGroup) as exc:
        await m.publish(Happened())
    assert [type(error) for error in exc.value.exceptions] == [HandlerTimeout]
    assert log == ["quick"]


async def test_it_can_skip_a_handler_and_needs_one_to_run(log: list[str]) -> None:
    async def skip(message: object, next: Next[Any]) -> None:
        log.append("skipped")

    m = subscribed(recorder(log, "a"), recorder(log, "b"))
    m.use(skip, per_handler=True)
    await m.publish(Happened())
    await m.publish(Renamed())  # no handlers
    assert log == ["skipped", "skipped"]


async def test_custom_strategies_run_the_wrapped_handlers(log: list[str]) -> None:
    class LastFirst:
        async def publish(self, calls: Sequence[NotificationCall], /) -> None:
            for call in reversed(calls):
                log.append(call.handler.__qualname__.upper())
                await call()

    m = subscribed(recorder(log, "a"), recorder(log, "b"), strategy=LastFirst())
    m.use(around(log, "each"), per_handler=True)
    await m.publish(Happened())
    assert log == ["B", "each(", "b", ")each", "A", "each(", "a", ")each"]


async def test_nothing_changes_for_messages_with_one_handler(log: list[str]) -> None:
    async def ask(message: Ask) -> str:
        return "answer"

    async def count(message: Count) -> AsyncIterator[int]:
        yield 1

    async def double(message: object, next: NextStream[int]) -> AsyncIterator[int]:
        async for item in next():
            yield item * 2

    m = Mediator()
    m.register(Ask, ask)
    m.register(Count, count)
    m.use(around(log, "inner"), order=2)
    m.use(around(log, "outer"), order=1, per_handler=True)
    m.use(double, per_handler=True)
    assert await m.send(Ask()) == "answer"
    assert log == ["outer(", "inner(", ")inner", ")outer"]
    async with m.stream(Count()) as items:
        assert [item async for item in items] == [2]


async def test_the_decorators_take_it_and_use_overrides_them(log: list[str]) -> None:
    def added(decorated: Any, **options: Any) -> bool:
        m = Mediator()
        m.use(decorated, **options)
        (registration,) = m.registrations().behaviors
        return registration.per_handler

    assert added(behavior(per_handler=True)(around(log, "x")))
    assert added(event_behavior(per_handler=True)(around(log, "x")))
    assert not added(behavior(around(log, "x")))
    assert not added(around(log, "x"))
    assert not added(behavior(per_handler=True)(around(log, "x")), per_handler=False)
    assert added(behavior(around(log, "x")), per_handler=True)


async def test_scanned_behaviors_and_those_added_after_a_publish_run(
    make_package: MakePackage, log: list[str]
) -> None:
    pkg = make_package(
        {
            "behaviors.py": """
                from mediary import behavior

                @behavior(per_handler=True)
                class Mark:
                    async def handle(self, message, next):
                        message.marks = getattr(message, "marks", 0) + 1
                        return await next()
            """
        }
    )
    m = subscribed(recorder(log, "a"), recorder(log, "b"))
    await m.publish(Happened())
    m.scan(pkg)
    message = Happened()
    await m.publish(message)
    assert vars(message) == {"marks": 2}
