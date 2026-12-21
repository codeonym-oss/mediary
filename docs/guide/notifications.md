# Notifications

A **notification** announces that something happened. Unlike a request, it goes to every one of its handlers — zero, one or many — and returns nothing. The code that publishes it doesn't know, or care, who listens.

## Publishing

Decorate the notification class with `@notification`, and write handlers for it as for requests:

```{code-block} python
:caption: shop/events.py
from dataclasses import dataclass

from mediary import handler, notification

sent = []


@notification
@dataclass
class OrderPlaced:
    order_id: int


@handler
async def email_customer(event: OrderPlaced) -> None:
    sent.append(f"email: order {event.order_id} confirmed")


@handler
async def update_stats(event: OrderPlaced) -> None:
    sent.append("stats updated")
```

```python
from mediary import Mediator
from shop.events import OrderPlaced, sent

mediator = Mediator()
mediator.scan("shop")

await mediator.publish(OrderPlaced(42))
assert sent == ["email: order 42 confirmed", "stats updated"]
```

Handlers run in order of their fully qualified names, so the order is the same on every run. Publishing a notification that has no handlers does nothing.

## Handling a base class

A handler runs for exactly the type it names. With `subclasses=True`, it also runs for every notification that inherits from it, so one handler can audit or forward them all, including those you add later:

```python
from dataclasses import dataclass

from mediary import handler, notification


class OrderEvent:  # a plain base class: it needs no decorator
    order_id: int


@notification
@dataclass
class OrderPaid(OrderEvent):
    order_id: int


@notification
@dataclass
class OrderCancelled(OrderEvent):
    order_id: int


history = []


@handler(subclasses=True)
async def record_history(event: OrderEvent) -> None:
    history.append((type(event).__name__, event.order_id))


mediator = Mediator()
mediator.register(OrderEvent, record_history)  # or scan it

await mediator.publish(OrderPaid(1))
await mediator.publish(OrderCancelled(2))
assert history == [("OrderPaid", 1), ("OrderCancelled", 2)]
```

It takes its place among the notification's other handlers by name, runs through the same publish strategy, and runs once per publish. The base must be a class the notifications inherit from, not a `Protocol`; `object` is a base of them all. Requests and streams have exactly one handler, so a handler of theirs can't take `subclasses=True`.

## Publish strategies

A **publish strategy** runs a notification's handlers. Two ship with mediary:

- **`Sequential()`**, the default, runs them one after another. The first error stops the rest and propagates.
- **`Concurrent()`** runs them all at once, in a task group. Every handler runs to completion even when some fail; their errors are then raised together, in an `ExceptionGroup` (a `BaseExceptionGroup` if a handler ended in `asyncio.CancelledError`, by awaiting a task that was cancelled).

Choose one per mediator, or per publish:

```python
from mediary import Concurrent, notification


@notification
class Shutdown:
    pass


async def close_database(event: Shutdown) -> None:
    raise ConnectionError("already closed")


async def flush_logs(event: Shutdown) -> None:
    sent.append("logs flushed")


mediator = Mediator(publish_strategy=Concurrent())
mediator.register(Shutdown, close_database)
mediator.register(Shutdown, flush_logs)

try:
    await mediator.publish(Shutdown())
except ExceptionGroup as group:
    failures = group.exceptions
assert [type(error) for error in failures] == [ConnectionError]
assert sent[-1] == "logs flushed"  # ran despite the other handler failing
```

`await mediator.publish(event, strategy=Sequential())` overrides the mediator's strategy for one publish.

`Concurrent(limit=5)` runs at most 5 handlers at a time, starting the next, in order, as each one finishes. Set it when every handler holds something scarce, such as a connection from a pool, so that many handlers can't exhaust it. Errors are grouped the same way, with or without a limit.

```python
mediator = Mediator(publish_strategy=Concurrent(limit=1))  # still every handler, despite errors
mediator.register(Shutdown, close_database)
mediator.register(Shutdown, flush_logs)

try:
    await mediator.publish(Shutdown())
except ExceptionGroup as group:
    assert [type(error) for error in group.exceptions] == [ConnectionError]
```

## Your own strategy

A `PublishStrategy` has one method, `publish(calls)`, which gets a `NotificationCall` for each handler: `await call()` runs the handler, `call.handler` is the handler as it was registered, and `call.notification` the notification. Here is one that logs failures and carries on:

```python
import logging
from collections.abc import Sequence

from mediary import NotificationCall


class BestEffort:
    async def publish(self, calls: Sequence[NotificationCall], /) -> None:
        for call in calls:
            try:
                await call()
            except Exception:
                logging.getLogger("events").exception(
                    "%s failed on %r", call.handler.__name__, call.notification
                )


mediator = Mediator(publish_strategy=BestEffort())
mediator.register(Shutdown, close_database)
mediator.register(Shutdown, flush_logs)
await mediator.publish(Shutdown())  # logs the ConnectionError, doesn't raise
```

Strategies are also where to hand notifications to a queue or a background task, for handlers that shouldn't delay the publisher.

## Behaviors

[Behaviors](behaviors.md) wrap a publish as a whole: `next()` runs the strategy over every handler. Use `kinds={"notification"}` for behaviors meant only for notifications, or `kinds={"request"}` to keep one off them.

Wrapping the whole publish isn't always what you want: when one handler fails, a retry would run them all again, even those that succeeded. With `per_handler=True`, a behavior wraps each handler instead, inside the strategy, and `next()` runs that one handler:

```python
from mediary import TransientError
from mediary.behaviors import RetryBehavior

attempts = []


@notification
class Refunded:
    pass


async def notify_bank(event: Refunded) -> None:
    attempts.append("bank")


async def notify_shop(event: Refunded) -> None:
    attempts.append("shop")
    if attempts.count("shop") < 3:
        raise TransientError("try again")


mediator = Mediator(publish_strategy=Concurrent(limit=1))
mediator.register(Refunded, notify_bank)
mediator.register(Refunded, notify_shop)
mediator.use(RetryBehavior(base_delay=0.001), kinds={"notification"}, per_handler=True)

await mediator.publish(Refunded())
assert attempts == ["bank", "shop", "shop", "shop"]  # only the handler that failed runs again
```

It works with every strategy, including your own, and `@behavior(per_handler=True)` does the same for a behavior of yours. The behavior sees each handler's own error, before `Concurrent` groups it. If it catches the error, the strategy counts that handler as successful.

In [CQRS](cqrs.md) terms, notifications are **events**: `@event` is a notification kind of its own.
