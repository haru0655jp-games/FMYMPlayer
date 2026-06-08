from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QAbstractItemView, QFrame,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from ..models.playlist import Playlist, PlaylistEntry
from ..models.track import Track


class PlaylistPanel(QWidget):
    play_track_requested = Signal(int)
    remove_track_requested = Signal(str)
    clear_requested = Signal()

    def __init__(self, playlist: Playlist, parent=None):
        super().__init__(parent)
        self._playlist = playlist
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QWidget()
        header.setStyleSheet("background: #1a1a1a;")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(12, 8, 12, 8)

        title = QLabel("プレイリスト")
        title.setFont(QFont("", 12, QFont.Weight.Bold))
        title.setStyleSheet("color: #e0e0e0;")

        self._count_label = QLabel("0曲")
        self._count_label.setStyleSheet("color: #888; font-size: 11px;")

        clear_btn = QPushButton("すべて削除")
        clear_btn.setStyleSheet("""
            QPushButton { background: transparent; color: #e74c3c;
                border: 1px solid #e74c3c; border-radius: 4px; padding: 4px 10px; font-size: 11px; }
            QPushButton:hover { background: #2a1a1a; }
        """)
        clear_btn.clicked.connect(self._on_clear)

        header_layout.addWidget(title)
        header_layout.addWidget(self._count_label)
        header_layout.addStretch()
        header_layout.addWidget(clear_btn)
        layout.addWidget(header)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("border-top: 1px solid #2a2a2a;")
        layout.addWidget(sep)

        self._list_widget = QListWidget()
        self._list_widget.setStyleSheet("""
            QListWidget { background: #141414; border: none; color: #ddd; }
            QListWidget::item { padding: 2px; border-bottom: 1px solid #1e1e1e; }
            QListWidget::item:selected { background: #1e3a2a; }
            QListWidget::item:hover { background: #1a1a1a; }
        """)
        self._list_widget.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._list_widget.itemDoubleClicked.connect(self._on_item_double_clicked)
        layout.addWidget(self._list_widget)

        self._empty_label = QLabel(
            "プレイリストは空です\n\n"
            "• 音楽ファイルをここにドラッグ&ドロップ\n"
            "• YouTubeから曲をダウンロードして追加\n"
            "• メニュー → ファイルを開く / フォルダを追加"
        )
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_label.setStyleSheet(
            "color: #555; padding: 40px; font-size: 13px; line-height: 1.8;"
        )
        layout.addWidget(self._empty_label)

        self._refresh_list()

    def _refresh_list(self):
        entries = self._playlist.get_entries()
        self._list_widget.clear()

        if entries:
            self._list_widget.setVisible(True)
            self._empty_label.setVisible(False)
        else:
            self._list_widget.setVisible(False)
            self._empty_label.setVisible(True)

        for i, entry in enumerate(entries):
            item_widget = PlaylistItemWidget(i + 1, entry)
            item_widget.play_clicked.connect(lambda idx=i: self.play_track_requested.emit(idx))
            item_widget.remove_clicked.connect(
                lambda tid=entry.track.id: self._on_remove(tid)
            )
            list_item = QListWidgetItem(self._list_widget)
            list_item.setSizeHint(item_widget.sizeHint())
            self._list_widget.addItem(list_item)
            self._list_widget.setItemWidget(list_item, item_widget)

        self._count_label.setText(f"{len(entries)}曲")

    def _on_item_double_clicked(self, item: QListWidgetItem):
        row = self._list_widget.row(item)
        self.play_track_requested.emit(row)

    def _on_remove(self, track_id: str):
        self.remove_track_requested.emit(track_id)
        self._refresh_list()

    def _on_clear(self):
        self.clear_requested.emit()
        self._refresh_list()

    def refresh(self):
        self._refresh_list()

    def highlight_current(self, index: int):
        for i in range(self._list_widget.count()):
            item = self._list_widget.item(i)
            w = self._list_widget.itemWidget(item)
            if isinstance(w, PlaylistItemWidget):
                w.set_active(i == index)


class PlaylistItemWidget(QWidget):
    play_clicked = Signal()
    remove_clicked = Signal()

    def __init__(self, index: int, entry: PlaylistEntry, parent=None):
        super().__init__(parent)
        self._active = False
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(8)

        self._num_label = QLabel(str(index))
        self._num_label.setFixedWidth(24)
        self._num_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._num_label.setStyleSheet("color: #666; font-size: 12px;")

        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)

        self._title_label = QLabel(entry.track.title)
        self._title_label.setStyleSheet("color: #ddd; font-size: 12px; font-weight: bold;")
        self._title_label.setWordWrap(False)

        self._artist_label = QLabel(
            f"{entry.track.artist} • {entry.track.duration_str()}"
        )
        self._artist_label.setStyleSheet("color: #777; font-size: 11px;")

        info_layout.addWidget(self._title_label)
        info_layout.addWidget(self._artist_label)

        play_btn = QPushButton("▶")
        play_btn.setFixedSize(28, 28)
        play_btn.setStyleSheet("""
            QPushButton { background: #1DB954; border-radius: 14px; color: white;
                border: none; font-size: 10px; }
            QPushButton:hover { background: #1ed760; }
        """)
        play_btn.clicked.connect(self.play_clicked)

        remove_btn = QPushButton("✕")
        remove_btn.setFixedSize(28, 28)
        remove_btn.setStyleSheet("""
            QPushButton { background: transparent; border: 1px solid #444;
                border-radius: 14px; color: #888; font-size: 11px; }
            QPushButton:hover { background: #2a1a1a; color: #e74c3c; border-color: #e74c3c; }
        """)
        remove_btn.clicked.connect(self.remove_clicked)

        layout.addWidget(self._num_label)
        layout.addLayout(info_layout, 1)
        layout.addWidget(play_btn)
        layout.addWidget(remove_btn)

    def set_active(self, active: bool):
        self._active = active
        color = "#1DB954" if active else "#ddd"
        self._title_label.setStyleSheet(
            f"color: {color}; font-size: 12px; font-weight: bold;"
        )
