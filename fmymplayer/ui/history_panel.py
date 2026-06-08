import json
import os
from datetime import datetime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QFrame, QAbstractItemView,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from ..models.track import Track


class HistoryPanel(QWidget):
    play_track_requested = Signal(Track)
    add_to_playlist = Signal(Track)
    status_message = Signal(str)

    HISTORY_FILE = "history.json"
    MAX_HISTORY = 100

    def __init__(self, parent=None):
        super().__init__(parent)
        self._history: list[dict] = []
        self._load_history()
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QWidget()
        header.setStyleSheet("background: #1a1a1a;")
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(12, 10, 12, 10)

        title = QLabel("最近の再生履歴")
        title.setFont(QFont("", 12, QFont.Weight.Bold))
        title.setStyleSheet("color: #e0e0e0;")

        clear_btn = QPushButton("履歴を消去")
        clear_btn.setStyleSheet("""
            QPushButton { background: transparent; color: #888; border: 1px solid #444;
                border-radius: 4px; padding: 4px 10px; font-size: 11px; }
            QPushButton:hover { color: #e74c3c; border-color: #e74c3c; }
        """)
        clear_btn.clicked.connect(self._on_clear)

        h_layout.addWidget(title)
        h_layout.addStretch()
        h_layout.addWidget(clear_btn)
        layout.addWidget(header)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("border-top: 1px solid #2a2a2a;")
        layout.addWidget(sep)

        self._list_widget = QListWidget()
        self._list_widget.setStyleSheet("""
            QListWidget { background: #141414; border: none; color: #ddd; }
            QListWidget::item { padding: 2px; border-bottom: 1px solid #1e1e1e; }
            QListWidget::item:selected { background: #1e1e3a; }
            QListWidget::item:hover { background: #1c1c1c; }
        """)
        layout.addWidget(self._list_widget)

        self._empty_label = QLabel(
            "再生履歴がありません。\n\n曲を再生すると、ここに履歴が記録されます。"
        )
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_label.setStyleSheet("color: #555; padding: 40px;")
        layout.addWidget(self._empty_label)

        self._refresh_list()

    def _refresh_list(self):
        self._list_widget.clear()
        if self._history:
            self._list_widget.setVisible(True)
            self._empty_label.setVisible(False)
            for entry in reversed(self._history):
                track = Track.from_dict(entry["track"])
                item_w = HistoryItem(track, entry.get("played_at", ""))
                item_w.play_clicked.connect(lambda t=track: self.play_track_requested.emit(t))
                item_w.add_clicked.connect(lambda t=track: self.add_to_playlist.emit(t))
                list_item = QListWidgetItem(self._list_widget)
                list_item.setSizeHint(item_w.sizeHint())
                self._list_widget.addItem(list_item)
                self._list_widget.setItemWidget(list_item, item_w)
        else:
            self._list_widget.setVisible(False)
            self._empty_label.setVisible(True)

    def add_entry(self, track: Track):
        entry = {
            "track": track.to_dict(),
            "played_at": datetime.now().strftime("%Y/%m/%d %H:%M"),
        }
        self._history = [
            h for h in self._history if h["track"].get("id") != track.id
        ]
        self._history.append(entry)
        if len(self._history) > self.MAX_HISTORY:
            self._history = self._history[-self.MAX_HISTORY:]
        self._save_history()
        self._refresh_list()

    def _on_clear(self):
        self._history.clear()
        self._save_history()
        self._refresh_list()
        self.status_message.emit("再生履歴を消去しました")

    def _load_history(self):
        if os.path.exists(self.HISTORY_FILE):
            try:
                with open(self.HISTORY_FILE, "r", encoding="utf-8") as f:
                    self._history = json.load(f)
            except Exception:
                self._history = []

    def _save_history(self):
        try:
            with open(self.HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(self._history, f, ensure_ascii=False, indent=2)
        except Exception:
            pass


class HistoryItem(QWidget):
    play_clicked = Signal()
    add_clicked = Signal()

    def __init__(self, track: Track, played_at: str, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(8)

        info = QVBoxLayout()
        info.setSpacing(2)

        title = QLabel(track.title)
        title.setStyleSheet("color: #ddd; font-size: 12px; font-weight: bold;")
        meta = QLabel(f"{track.artist}  •  {played_at}  •  {track.duration_str()}")
        meta.setStyleSheet("color: #777; font-size: 11px;")

        info.addWidget(title)
        info.addWidget(meta)

        play_btn = QPushButton("▶")
        play_btn.setFixedSize(28, 28)
        play_btn.setStyleSheet("""
            QPushButton { background: #1DB954; border-radius: 14px; color: white; border: none; }
            QPushButton:hover { background: #1ed760; }
        """)
        play_btn.clicked.connect(self.play_clicked)

        add_btn = QPushButton("+")
        add_btn.setFixedSize(28, 28)
        add_btn.setToolTip("プレイリストに追加")
        add_btn.setStyleSheet("""
            QPushButton { background: transparent; border: 1px solid #444;
                border-radius: 14px; color: #888; font-size: 14px; }
            QPushButton:hover { border-color: #1DB954; color: #1DB954; }
        """)
        add_btn.clicked.connect(self.add_clicked)

        layout.addLayout(info, 1)
        layout.addWidget(play_btn)
        layout.addWidget(add_btn)
