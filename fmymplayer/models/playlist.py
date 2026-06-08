from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from .track import Track


@dataclass
class PlaylistEntry:
    track: Track
    added_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict:
        return {
            "track": self.track.to_dict(),
            "added_at": self.added_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "PlaylistEntry":
        return cls(
            track=Track.from_dict(data.get("track", {})),
            added_at=data.get("added_at", datetime.now().isoformat()),
        )


class Playlist:
    def __init__(self):
        self._entries: list[PlaylistEntry] = []
        self._current_index: int = -1

    def add(self, track: Track) -> bool:
        for entry in self._entries:
            if entry.track.id == track.id:
                return False
        self._entries.append(PlaylistEntry(track=track))
        return True

    def remove(self, track_id: str) -> bool:
        before = len(self._entries)
        self._entries = [e for e in self._entries if e.track.id != track_id]
        removed = len(self._entries) < before
        if removed and self._current_index >= len(self._entries):
            self._current_index = len(self._entries) - 1
        return removed

    def clear(self):
        self._entries.clear()
        self._current_index = -1

    def get_entries(self) -> list[PlaylistEntry]:
        return list(self._entries)

    def get_current(self) -> Optional[Track]:
        if 0 <= self._current_index < len(self._entries):
            return self._entries[self._current_index].track
        return None

    def set_current(self, index: int):
        if 0 <= index < len(self._entries):
            self._current_index = index

    def next(self, shuffle: bool = False) -> Optional[Track]:
        if not self._entries:
            return None
        if shuffle:
            import random
            self._current_index = random.randrange(len(self._entries))
        else:
            self._current_index = (self._current_index + 1) % len(self._entries)
        return self.get_current()

    def previous(self) -> Optional[Track]:
        if not self._entries:
            return None
        self._current_index = (self._current_index - 1) % len(self._entries)
        return self.get_current()

    def __len__(self) -> int:
        return len(self._entries)

    def to_list(self) -> list[dict]:
        return [e.to_dict() for e in self._entries]

    @classmethod
    def from_list(cls, data: list[dict]) -> "Playlist":
        pl = cls()
        for item in data:
            entry = PlaylistEntry.from_dict(item)
            pl._entries.append(entry)
        return pl
