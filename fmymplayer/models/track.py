from dataclasses import dataclass
from typing import Optional


@dataclass
class Track:
    id: str
    title: str
    artist: str = ""
    duration: int = 0
    file_path: str = ""
    youtube_id: str = ""
    thumbnail_url: str = ""
    source: str = "youtube"

    @classmethod
    def from_yt_info(cls, info: dict) -> "Track":
        return cls(
            id=info.get("id", ""),
            title=info.get("title", ""),
            artist=info.get("uploader", ""),
            duration=info.get("duration", 0),
            youtube_id=info.get("id", ""),
            thumbnail_url=info.get("thumbnail", ""),
            source="youtube",
        )

    def duration_str(self) -> str:
        if self.duration <= 0:
            return "0:00"
        minutes = self.duration // 60
        seconds = self.duration % 60
        return f"{minutes}:{seconds:02d}"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "artist": self.artist,
            "duration": self.duration,
            "file_path": self.file_path,
            "youtube_id": self.youtube_id,
            "thumbnail_url": self.thumbnail_url,
            "source": self.source,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Track":
        return cls(
            id=data.get("id", ""),
            title=data.get("title", ""),
            artist=data.get("artist", ""),
            duration=data.get("duration", 0),
            file_path=data.get("file_path", ""),
            youtube_id=data.get("youtube_id", ""),
            thumbnail_url=data.get("thumbnail_url", ""),
            source=data.get("source", "youtube"),
        )
