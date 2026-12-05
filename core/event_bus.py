from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable


class EventBus:
    def __init__(self) -> None:
        self._handlers: dict[str, list[Callable[[object], None]]] = defaultdict(list)

    def subscribe(self, event_type: str, handler: Callable[[object], None]) -> Callable[[], None]:
        self._handlers[event_type].append(handler)

        def unsubscribe() -> None:
            if handler in self._handlers[event_type]:
                self._handlers[event_type].remove(handler)

        return unsubscribe

    def publish(self, event_type: str, payload: object = None) -> None:
        for handler in tuple(self._handlers.get(event_type, ())):
            handler(payload)
