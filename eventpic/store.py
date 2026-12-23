"""Keep events in memory for a short time. Nothing is written to disk."""
import secrets
import threading
import time
from dataclasses import dataclass, field

from .faces import is_match

MAX_PHOTOS = 40
MAX_EVENTS = 10
KEEP_SECONDS = 2 * 60 * 60


class TooManyEvents(RuntimeError):
    pass


@dataclass
class Photo:
    jpeg: bytes
    faces: list


@dataclass
class Event:
    name: str
    photos: list
    created: float
    code: str = field(default_factory=lambda: secrets.token_urlsafe(16))

    def photos_of(self, selfie):
        return [p for p in self.photos if is_match(selfie, p.faces)]


class EventStore:
    def __init__(self, clock=time.time):
        self._events = {}
        self._clock = clock
        self._lock = threading.Lock()

    def _drop_old(self):
        now = self._clock()
        self._events = {c: e for c, e in self._events.items() if now - e.created < KEEP_SECONDS}

    def add(self, name, photos):
        if not photos or len(photos) > MAX_PHOTOS:
            raise ValueError(f"Add between 1 and {MAX_PHOTOS} photos.")
        with self._lock:
            self._drop_old()
            if len(self._events) >= MAX_EVENTS:
                raise TooManyEvents("The demo is full right now. Please try again later.")
            event = Event(name.strip()[:80] or "My event", photos, self._clock())
            self._events[event.code] = event
            return event

    def get(self, code):
        with self._lock:
            self._drop_old()
            return self._events.get(code)

    def delete(self, code):
        with self._lock:
            self._events.pop(code, None)
