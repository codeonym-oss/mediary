"""
Type-level tests: pyright (strict) checks this file in CI.

`assert_type` fails type checking if the inferred type differs; each
`pyright: ignore[...]` asserts an error IS reported (unused ignores are errors).
"""

from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from typing import Any, TypeVar, assert_type

import pytest

from mediary import (
    Mediator,
    Next,
    NextStream,
    Returns,
    Stream,
    Yields,
    behavior,
    handler,
    request,
    retryable,
    stream_request,
)
from mediary.cqrs import (
    Command,
    CommandHandler,
    CommandSender,
    Event,
    EventHandler,
    EventPublisher,
    Query,
    QueryHandler,
    QuerySender,
    StreamQuery,
    StreamQueryHandler,
    StreamQuerySender,
    command,
    command_behavior,
    command_handler,
    event,
    event_behavior,
    event_handler,
    query,
    query_behavior,
    query_handler,
    stream_query,
    stream_query_behavior,
    stream_query_handler,
)
from mediary.testing import RecordingMediator

T = TypeVar("T")


@request
@dataclass
class GetName(Returns[str]):
    user_id: int


@request
@dataclass
class Delete(Returns[None]):
    user_id: int


@request
class Untyped:
    pass


class GetNameHandler:
    async def handle(self, request: GetName) -> str:
        return "ada"


class DeleteHandler:
    async def handle(self, request: Delete) -> None:
        return None


class UntypedHandler:
    async def handle(self, request: Untyped) -> int:
        return 1


async def test_send_is_typed_from_returns() -> None:
    m = Mediator()
    m.register(GetName, GetNameHandler)
    m.register(Delete, DeleteHandler)
    m.register(Untyped, UntypedHandler)

    assert_type(await m.send(GetName(1)), str)
    assert_type(await m.send(Delete(1)), None)
    assert_type(await m.send(Untyped()), Any)


def test_register_rejects_a_handler_for_another_request() -> None:
    # Registration doesn't inspect hints at runtime, so only the static error is under test.
    Mediator().register(GetName, DeleteHandler)  # pyright: ignore[reportArgumentType]


def test_handler_keeps_the_decorated_class_type() -> None:
    assert_type(handler(GetNameHandler), type[GetNameHandler])
    assert_type(handler(GetName)(GetNameHandler), type[GetNameHandler])


async def get_name(request: GetName, other: Untyped) -> str:
    return "ada"


def test_register_accepts_matching_function_handlers() -> None:
    Mediator().register(GetName, get_name)
    Mediator().register(Delete, get_name)  # pyright: ignore[reportArgumentType]


class SyncGetNameHandler:
    def handle(self, request: GetName) -> str:
        return "ada"


def sync_get_name(request: GetName, other: Untyped) -> str:
    return "ada"


async def test_sync_handlers_are_registered_and_typed_like_async_ones() -> None:
    Mediator().register(Delete, SyncGetNameHandler)  # pyright: ignore[reportArgumentType]
    Mediator().register(Delete, sync_get_name)  # pyright: ignore[reportArgumentType]
    Mediator().register(GetName, sync_get_name)
    m = Mediator()
    m.register(GetName, SyncGetNameHandler)
    assert_type(await m.send(GetName(1)), str)


def test_handler_keeps_the_decorated_sync_types() -> None:
    assert_type(handler(SyncGetNameHandler), type[SyncGetNameHandler])
    assert_type(handler(GetName)(SyncGetNameHandler), type[SyncGetNameHandler])
    decorated: Callable[[GetName, Untyped], str] = handler(sync_get_name)
    assert decorated is sync_get_name


class Passthrough:
    async def handle(self, request: object, next: Next[T]) -> T:
        return await next()


async def passthrough(request: object, next: Next[T]) -> T:
    return await next()


def test_behavior_keeps_the_decorated_type() -> None:
    assert_type(behavior(Passthrough), type[Passthrough])
    assert_type(behavior(order=1)(Passthrough), type[Passthrough])
    Mediator().use(behavior(passthrough))


@command
@dataclass
class Rename(Command[None]):
    name: str


@query
@dataclass
class CountUsers(Query[int]):
    pass


async def rename(request: Rename) -> None:
    pass


async def count_users(request: CountUsers) -> int:
    return 1


async def use_senders(commands: CommandSender, queries: QuerySender) -> None:
    assert_type(await queries.send(CountUsers()), int)
    assert_type(await commands.send(Rename("ada")), None)
    # Each is sent all the same at runtime; only the static errors are under test.
    await queries.send(Rename("ada"))  # pyright: ignore[reportArgumentType]
    await commands.send(CountUsers())  # pyright: ignore[reportArgumentType]


async def test_a_mediator_is_both_senders_and_each_sends_only_its_kind() -> None:
    m = Mediator()
    m.register(Rename, rename)
    m.register(CountUsers, count_users)
    await use_senders(m, m)
    assert_type(command(Rename), type[Rename])


@event
@dataclass
class Renamed:
    name: str


@event
@dataclass
class NameChanged(Event):
    name: str


async def use_publisher(events: EventPublisher) -> None:
    await events.publish(NameChanged("ada"))


async def publish_non_events(events: EventPublisher) -> None:
    # Never run: publishing a request raises at runtime; only the static errors are under test.
    await events.publish(Rename("ada"))  # pyright: ignore[reportArgumentType]
    await events.publish(CountUsers())  # pyright: ignore[reportArgumentType]
    await events.publish(Renamed("ada"))  # pyright: ignore[reportArgumentType]


async def test_a_mediator_is_an_event_publisher_that_publishes_only_events() -> None:
    await use_publisher(Mediator())
    assert_type(event(NameChanged), type[NameChanged])


class RenameHandler(CommandHandler[Rename, None]):
    async def handle(self, request: Rename) -> None:
        pass


class CountUsersHandler(QueryHandler[CountUsers, int]):
    async def handle(self, request: CountUsers) -> int:
        return 1


class NameChangedHandler(EventHandler[NameChanged]):
    async def handle(self, request: NameChanged) -> None:
        pass


# A query is not a command, nor a command a query.
class QueryAsCommand(CommandHandler[CountUsers, int]):  # pyright: ignore[reportInvalidTypeForm]
    async def handle(self, request: CountUsers) -> int:
        return 1


class CommandAsQuery(QueryHandler[Rename, None]):  # pyright: ignore[reportInvalidTypeForm]
    async def handle(self, request: Rename) -> None:
        pass


class CommandAsEvent(EventHandler[Rename]):  # pyright: ignore[reportInvalidTypeForm]
    async def handle(self, request: Rename) -> None:
        pass


class QueryAsEvent(EventHandler[CountUsers]):  # pyright: ignore[reportInvalidTypeForm]
    async def handle(self, request: CountUsers) -> None:
        pass


# `Renamed` is an event, but doesn't subclass `Event`.
class PlainEvent(EventHandler[Renamed]):  # pyright: ignore[reportInvalidTypeForm]
    async def handle(self, request: Renamed) -> None:
        pass


class WrongResult(QueryHandler[CountUsers, int]):
    async def handle(self, request: CountUsers) -> str:  # pyright: ignore[reportIncompatibleMethodOverride]
        return "one"


def test_kind_handler_protocols_type_check_the_handler() -> None:
    m = Mediator()
    m.register(Rename, RenameHandler)
    m.register(CountUsers, CountUsersHandler)
    m.register(NameChanged, NameChangedHandler)
    handler_: CommandHandler[Rename, None] = RenameHandler()
    assert handler_ is not None


def test_kind_decorators_keep_the_decorated_types() -> None:
    assert_type(command_handler(RenameHandler), type[RenameHandler])
    assert_type(query_handler(CountUsers)(CountUsersHandler), type[CountUsersHandler])
    assert_type(event_handler(lifetime="singleton")(NameChangedHandler), type[NameChangedHandler])
    decorated: Callable[[CountUsers], Awaitable[int]] = query_handler(count_users)
    assert decorated is count_users
    assert_type(command_behavior(Passthrough), type[Passthrough])
    assert_type(query_behavior(order=1)(Passthrough), type[Passthrough])
    assert event_behavior(passthrough) is passthrough
    with pytest.raises(TypeError):  # the kind is fixed: no kinds= to override it
        query_behavior(kinds={"command"})  # pyright: ignore[reportCallIssue]


class Flaky(Exception):
    pass


def test_retryable_keeps_the_exception_type() -> None:
    assert_type(retryable(Flaky), type[Flaky])
    with pytest.raises(TypeError):
        retryable(int)  # pyright: ignore[reportArgumentType]


@stream_request
@dataclass
class ListNames(Yields[str]):
    pass


async def list_names(request: ListNames) -> AsyncIterator[str]:
    yield "ada"


class ListNamesHandler:
    async def handle(self, request: ListNames) -> AsyncIterator[str]:
        yield "ada"


async def upper(request: object, next: NextStream[str]) -> AsyncIterator[str]:
    async for name in next():
        yield name.upper()


class Upper:
    async def handle(self, request: object, next: NextStream[str]) -> AsyncIterator[str]:
        async for name in next():
            yield name.upper()


async def test_stream_is_typed_from_yields() -> None:
    m = RecordingMediator()
    m.register(ListNames, list_names)
    Mediator().register(ListNames, ListNamesHandler)
    m.use(behavior(upper))
    assert_type(behavior(Upper), type[Upper])
    decorated: Callable[[ListNames], AsyncIterator[str]] = handler(list_names)
    assert decorated is list_names
    assert_type(m.stream(ListNames()), Stream[str])
    async with m.stream(ListNames()) as names:
        async for name in names:
            assert_type(name, str)
    m.stub(ListNames, ["grace"])


@stream_query
@dataclass
class ExportNames(StreamQuery[str]):
    pass


async def export_names(query: ExportNames) -> AsyncIterator[str]:
    yield "ada"


class ExportNamesHandler(StreamQueryHandler[ExportNames, str]):
    async def handle(self, query: ExportNames) -> AsyncIterator[str]:
        yield "ada"


# A query is not a stream query.
class QueryAsStream(StreamQueryHandler[CountUsers, int]):  # pyright: ignore[reportInvalidTypeForm]
    async def handle(self, query: CountUsers) -> AsyncIterator[int]:
        yield 1


async def use_stream_queries(queries: StreamQuerySender) -> None:
    async with queries.stream(ExportNames()) as names:
        assert_type(names, Stream[str])
        assert [name async for name in names] == ["ada"]


async def stream_non_stream_queries(queries: StreamQuerySender) -> None:
    # Never run: only the static errors are under test.
    queries.stream(CountUsers())  # pyright: ignore[reportArgumentType]
    queries.stream(ListNames())  # pyright: ignore[reportArgumentType]


async def test_a_mediator_streams_stream_queries_typed_from_the_base() -> None:
    m = Mediator()
    m.register(ExportNames, export_names)
    assert_type(m.stream(ExportNames()), Stream[str])
    await use_stream_queries(m)
    assert_type(stream_query(ExportNames), type[ExportNames])
    assert_type(stream_query_handler(ExportNamesHandler), type[ExportNamesHandler])
    assert_type(stream_query_behavior(order=1)(Passthrough), type[Passthrough])
