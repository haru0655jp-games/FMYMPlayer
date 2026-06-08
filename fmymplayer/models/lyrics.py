from dataclasses import dataclass, field
from typing import Optional


NOTE_TO_DOREMI = {
    "C": "ド", "C#": "ド#", "Db": "レb",
    "D": "レ", "D#": "レ#", "Eb": "ミb",
    "E": "ミ",
    "F": "ファ", "F#": "ファ#", "Gb": "ソb",
    "G": "ソ", "G#": "ソ#", "Ab": "ラb",
    "A": "ラ", "A#": "ラ#", "Bb": "シb",
    "B": "シ",
}

SCALE_DEGREES = ["ド", "レ", "ミ", "ファ", "ソ", "ラ", "シ"]


@dataclass
class LyricsLine:
    text: str
    timestamp: float = 0.0
    doremi: str = ""


@dataclass
class LyricsData:
    track_id: str
    title: str
    artist: str
    lines: list[LyricsLine] = field(default_factory=list)
    raw_text: str = ""

    @classmethod
    def from_genius_response(cls, data: dict, track_id: str = "") -> "LyricsData":
        result = data.get("result", {})
        return cls(
            track_id=track_id,
            title=result.get("title", ""),
            artist=result.get("primary_artist", {}).get("name", ""),
        )

    def get_full_text(self) -> str:
        if self.raw_text:
            return self.raw_text
        return "\n".join(line.text for line in self.lines)

    def generate_doremi_text(self, key: str = "C") -> str:
        """西洋音階をドレミ表記に変換したテキストを生成する"""
        if not self.raw_text:
            return ""

        result_lines = []
        for raw_line in self.raw_text.split("\n"):
            doremi_line = _convert_line_to_doremi(raw_line, key)
            result_lines.append(doremi_line if doremi_line else raw_line)

        return "\n".join(result_lines)

    def to_dict(self) -> dict:
        return {
            "track_id": self.track_id,
            "title": self.title,
            "artist": self.artist,
            "raw_text": self.raw_text,
            "lines": [
                {"text": l.text, "timestamp": l.timestamp, "doremi": l.doremi}
                for l in self.lines
            ],
        }


def _convert_line_to_doremi(line: str, key: str = "C") -> str:
    """歌詞の1行をドレミ表記に変換を試みる（コード記号がある場合）"""
    import re
    chord_pattern = re.compile(
        r'\b([A-G][#b]?(?:m|maj|min|dim|aug|sus|add)?(?:\d+)?(?:/[A-G][#b]?)?)\b'
    )

    def replace_chord(match: re.Match) -> str:
        chord = match.group(0)
        root = re.match(r'[A-G][#b]?', chord)
        if root:
            root_str = root.group(0)
            doremi = NOTE_TO_DOREMI.get(root_str, root_str)
            return chord.replace(root_str, doremi, 1)
        return chord

    if re.search(r'\b[A-G][#b]?\b', line):
        return chord_pattern.sub(replace_chord, line)
    return ""


def note_to_doremi(note: str) -> str:
    return NOTE_TO_DOREMI.get(note, note)
