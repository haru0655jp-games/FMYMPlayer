from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QListWidget, QListWidgetItem, QFrame,
    QProgressBar, QAbstractItemView,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from ..models.track import Track
from ..api.youtube_api import YouTubeAPI


class YouTubePanel(QWidget):
    status_message = Signal(str)
    track_downloaded = Signal(Track)
    add_to_playlist = Signal(Track)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._api = YouTubeAPI()
        self._tracks: list[Track] = []
        self._downloading: dict[str, bool] = {}
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QWidget()
        header.setStyleSheet("background: #1a1a1a;")
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(12, 10, 12, 10)
        title = QLabel("YouTube 音源取得")
        title.setFont(QFont("", 12, QFont.Weight.Bold))
        title.setStyleSheet("color: #e0e0e0;")
        h_layout.addWidget(title)
        layout.addWidget(header)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("border-top: 1px solid #2a2a2a;")
        layout.addWidget(sep)

        search_bar = QWidget()
        search_bar.setStyleSheet("background: #181818;")
        search_layout = QHBoxLayout(search_bar)
        search_layout.setContentsMargins(12, 10, 12, 10)
        search_layout.setSpacing(8)

        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("曲名・アーティスト名・YouTube URLを入力...")
        self._search_input.setStyleSheet("""
            QLineEdit { background: #2a2a2a; border: 1px solid #3a3a3a; border-radius: 4px;
                color: #ddd; padding: 8px 12px; font-size: 13px; }
            QLineEdit:focus { border-color: #ff0000; }
        """)
        self._search_input.returnPressed.connect(self._on_search)

        self._search_btn = QPushButton("検索")
        self._search_btn.setStyleSheet("""
            QPushButton { background: #cc0000; border: none; border-radius: 4px;
                color: white; padding: 8px 20px; font-weight: bold; }
            QPushButton:hover { background: #ff0000; }
            QPushButton:disabled { background: #3a1a1a; color: #555; }
        """)
        self._search_btn.clicked.connect(self._on_search)

        search_layout.addWidget(self._search_input, 1)
        search_layout.addWidget(self._search_btn)
        layout.addWidget(search_bar)

        self._result_list = QListWidget()
        self._result_list.setStyleSheet("""
            QListWidget { background: #141414; border: none; color: #ddd; }
            QListWidget::item { padding: 2px; border-bottom: 1px solid #1e1e1e; }
            QListWidget::item:selected { background: #2a1a1a; }
            QListWidget::item:hover { background: #1c1c1c; }
        """)
        self._result_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        layout.addWidget(self._result_list)

        self._empty_label = QLabel(
            "YouTube動画を検索してMP3でダウンロードできます。\n\n"
            "曲名またはYouTube URLを入力してください。"
        )
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_label.setStyleSheet("color: #555; padding: 40px;")
        layout.addWidget(self._empty_label)

        self._result_list.setVisible(False)

        status_bar = QWidget()
        status_bar.setStyleSheet("background: #181818; border-top: 1px solid #2a2a2a;")
        status_layout = QHBoxLayout(status_bar)
        status_layout.setContentsMargins(12, 6, 12, 6)
        self._status_label = QLabel("準備完了")
        self._status_label.setStyleSheet("color: #888; font-size: 11px;")
        status_layout.addWidget(self._status_label)
        layout.addWidget(status_bar)

    def _on_search(self):
        query = self._search_input.text().strip()
        if not query:
            return
        self._search_btn.setEnabled(False)
        self._empty_label.setText("検索中...")
        self._empty_label.setVisible(True)
        self._result_list.setVisible(False)
        self.status_message.emit(f"YouTube検索中: {query}")

        self._api.search(
            query=query,
            on_success=self._on_results,
            on_error=self._on_error,
        )

    def _on_results(self, tracks: list[Track]):
        from PySide6.QtCore import QTimer
        self._tracks = tracks
        QTimer.singleShot(0, self._display_results)

    def _display_results(self):
        self._search_btn.setEnabled(True)
        self._result_list.clear()

        if not self._tracks:
            self._empty_label.setText("検索結果が見つかりませんでした。")
            return

        self._empty_label.setVisible(False)
        self._result_list.setVisible(True)

        for track in self._tracks:
            item_w = YouTubeTrackItem(track)
            item_w.download_clicked.connect(lambda t=track: self._on_download(t))
            item_w.add_to_playlist_clicked.connect(lambda t=track: self.add_to_playlist.emit(t))
            list_item = QListWidgetItem(self._result_list)
            list_item.setSizeHint(item_w.sizeHint())
            self._result_list.addItem(list_item)
            self._result_list.setItemWidget(list_item, item_w)

        self.status_message.emit(f"YouTube検索結果: {len(self._tracks)} 件")

    def _on_download(self, track: Track):
        if self._downloading.get(track.youtube_id):
            return
        self._downloading[track.youtube_id] = True
        self.status_message.emit(f"ダウンロード開始: {track.title}")

        item_widget = self._find_item_widget(track.youtube_id)

        def on_progress(pct: float, label: str):
            from PySide6.QtCore import QTimer
            if item_widget:
                QTimer.singleShot(0, lambda: item_widget.set_progress(pct, label))

        def on_success(filepath: str):
            from PySide6.QtCore import QTimer
            self._downloading[track.youtube_id] = False
            track.file_path = filepath
            if item_widget:
                QTimer.singleShot(0, lambda: item_widget.set_downloaded())
            self.track_downloaded.emit(track)
            self.add_to_playlist.emit(track)
            self.status_message.emit(f"ダウンロード完了: {track.title}")

        def on_error(error: str):
            from PySide6.QtCore import QTimer
            self._downloading[track.youtube_id] = False
            if item_widget:
                QTimer.singleShot(0, lambda: item_widget.set_error())
            self.status_message.emit(f"ダウンロードエラー: {error}")

        self._api.download_audio(
            youtube_id=track.youtube_id,
            on_progress=on_progress,
            on_success=on_success,
            on_error=on_error,
        )

    def _find_item_widget(self, youtube_id: str) -> "YouTubeTrackItem | None":
        for i in range(self._result_list.count()):
            item = self._result_list.item(i)
            w = self._result_list.itemWidget(item)
            if isinstance(w, YouTubeTrackItem) and w._track.youtube_id == youtube_id:
                return w
        return None

    def _on_error(self, error: str):
        from PySide6.QtCore import QTimer
        QTimer.singleShot(0, lambda: self._show_error(error))

    def _show_error(self, error: str):
        self._search_btn.setEnabled(True)
        self._empty_label.setText(f"エラー: {error}")
        self.status_message.emit(f"YouTube エラー: {error}")


class YouTubeTrackItem(QWidget):
    download_clicked = Signal()
    add_to_playlist_clicked = Signal()

    def __init__(self, track: Track, parent=None):
        super().__init__(parent)
        self._track = track
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(4)

        top = QHBoxLayout()
        top.setSpacing(8)

        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)

        self._title_label = QLabel(track.title)
        self._title_label.setStyleSheet("color: #ddd; font-size: 12px; font-weight: bold;")
        self._title_label.setWordWrap(True)

        self._meta_label = QLabel(
            f"{track.artist}  •  {track.duration_str()}"
        )
        self._meta_label.setStyleSheet("color: #888; font-size: 11px;")

        info_layout.addWidget(self._title_label)
        info_layout.addWidget(self._meta_label)

        self._add_btn = QPushButton("リストに追加")
        self._add_btn.setFixedHeight(28)
        self._add_btn.setStyleSheet("""
            QPushButton { background: transparent; border: 1px solid #444;
                border-radius: 4px; color: #aaa; font-size: 11px; padding: 0 8px; }
            QPushButton:hover { border-color: #1DB954; color: #1DB954; }
        """)
        self._add_btn.clicked.connect(self.add_to_playlist_clicked)

        self._dl_btn = QPushButton("⬇ DL")
        self._dl_btn.setFixedSize(60, 28)
        self._dl_btn.setStyleSheet("""
            QPushButton { background: #cc0000; border: none; border-radius: 4px;
                color: white; font-size: 11px; font-weight: bold; }
            QPushButton:hover { background: #ff0000; }
            QPushButton:disabled { background: #3a1a1a; color: #555; }
        """)
        self._dl_btn.clicked.connect(self._on_dl_clicked)

        top.addLayout(info_layout, 1)
        top.addWidget(self._add_btn)
        top.addWidget(self._dl_btn)
        layout.addLayout(top)

        self._progress_bar = QProgressBar()
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setFixedHeight(4)
        self._progress_bar.setVisible(False)
        self._progress_bar.setStyleSheet("""
            QProgressBar { background: #2a2a2a; border: none; border-radius: 2px; }
            QProgressBar::chunk { background: #cc0000; border-radius: 2px; }
        """)
        layout.addWidget(self._progress_bar)

        self._progress_label = QLabel("")
        self._progress_label.setStyleSheet("color: #888; font-size: 10px;")
        self._progress_label.setVisible(False)
        layout.addWidget(self._progress_label)

    def _on_dl_clicked(self):
        self._dl_btn.setEnabled(False)
        self._dl_btn.setText("⏳")
        self._progress_bar.setVisible(True)
        self._progress_label.setVisible(True)
        self.download_clicked.emit()

    def set_progress(self, pct: float, label: str):
        self._progress_bar.setValue(int(pct))
        self._progress_label.setText(label)

    def set_downloaded(self):
        self._dl_btn.setText("✓")
        self._dl_btn.setStyleSheet("""
            QPushButton { background: #1DB954; border: none; border-radius: 4px;
                color: white; font-size: 11px; font-weight: bold; }
        """)
        self._progress_bar.setVisible(False)
        self._progress_label.setText("ダウンロード完了 → プレイリストに追加されました")

    def set_error(self):
        self._dl_btn.setEnabled(True)
        self._dl_btn.setText("⬇ DL")
        self._dl_btn.setStyleSheet("""
            QPushButton { background: #cc0000; border: none; border-radius: 4px;
                color: white; font-size: 11px; font-weight: bold; }
            QPushButton:hover { background: #ff0000; }
        """)
        self._progress_bar.setVisible(False)
        self._progress_label.setText("エラーが発生しました")
