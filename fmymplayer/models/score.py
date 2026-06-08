from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Score:
    id: str
    title: str
    artist: str = ""
    composer: str = ""
    description: str = ""
    thumbnail_url: str = ""
    score_url: str = ""
    key: str = ""
    time_signature: str = ""
    tempo: int = 0
    tags: list[str] = field(default_factory=list)

    @classmethod
    def from_flat_response(cls, data: dict) -> "Score":
        return cls(
            id=data.get("id", ""),
            title=data.get("title", "無題"),
            artist=data.get("user", {}).get("name", ""),
            description=data.get("description", ""),
            thumbnail_url=data.get("thumbnailUrl", ""),
            score_url=data.get("htmlUrl", ""),
            tags=data.get("tags", []),
        )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "artist": self.artist,
            "composer": self.composer,
            "description": self.description,
            "thumbnail_url": self.thumbnail_url,
            "score_url": self.score_url,
            "key": self.key,
            "time_signature": self.time_signature,
            "tempo": self.tempo,
            "tags": self.tags,
        }
