"""
Event system for the backtest engine.
"""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class EventType(Enum):
    """Event types in the backtest system"""
    BAR = "bar"
    TICK = "tick"
    ORDER = "order"
    FILL = "fill"
    TIMER = "timer"


@dataclass
class Event:
    """Base event class"""
    type: EventType
    datetime: datetime
    data: Any = None


class EventEmitter:
    """Simple event emitter for handling events"""

    def __init__(self):
        self._handlers = {}

    def on(self, event_type: EventType, handler):
        """Register event handler"""
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)

    def off(self, event_type: EventType, handler):
        """Remove event handler"""
        if event_type in self._handlers:
            self._handlers[event_type].remove(handler)

    def emit(self, event: Event):
        """Emit an event to all registered handlers"""
        handlers = self._handlers.get(event.type, [])
        for handler in handlers:
            handler(event)
