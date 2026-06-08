from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QLineEdit, QFrame, QComboBox, QSplitter,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from ..models.lyrics import LyricsData, note_to_doremi
from ..api.lyrics_api import LyricsAPI


class LyricsPanel(QWidget):
    status_message = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._api = LyricsAPI()
        self._current_lyrics: LyricsData | None = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QWidget()
        header.setStyleSheet("background: #1a1a1a;")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(12, 10, 12, 10)
        header_layout.setSpacing(8)

        title_lbl = QLabel("歌詞 / ドレミ")
        title_lbl.setFont(QFont("", 12, QFont.Weight.Bold))
        title_lbl.setStyleSheet("color: #e0e0e0;")
        header_layout.addWidget(title_lbl)
        header_layout.addStretch()
        layout.addWidget(header)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("border-top: 1px solid #2a2a2a;")
        layout.addWidget(sep)

        search_bar = QWidget()
        search_bar.setStyleSheet("background: #181818; padding: 4px;")
        search_layout = QHBoxLayout(search_bar)
        search_layout.setContentsMargins(12, 8, 12, 8)
        search_layout.setSpacing(8)

        self._title_input = QLineEdit()
        self._title_input.setPlaceholderText("曲名")
        self._title_input.setStyleSheet("""
            QLineEdit { background: #2a2a2a; border: 1px solid #3a3a3a; border-radius: 4px;
                color: #ddd; padding: 6px 10px; }
            QLineEdit:focus { border-color: #1DB954; }
        """)

        self._artist_input = QLineEdit()
        self._artist_input.setPlaceholderText("アーティスト名")
        self._artist_input.setStyleSheet(self._title_input.styleSheet())

        self._key_combo = QComboBox()
        self._key_combo.addItems(["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"])
        self._key_combo.setFixedWidth(70)
        self._key_combo.setStyleSheet("""
            QComboBox { background: #2a2a2a; border: 1px solid #3a3a3a; border-radius: 4px;
                color: #ddd; padding: 5px 8px; }
            QComboBox::drop-down { border: none; }
        """)
        self._key_combo.setToolTip("キー（ドレミ変換用）")

        self._search_btn = QPushButton("検索")
        self._search_btn.setStyleSheet("""
            QPushButton { background: #1DB954; border: none; border-radius: 4px;
                color: white; padding: 6px 16px; font-weight: bold; }
            QPushButton:hover { background: #1ed760; }
            QPushButton:disabled { background: #1a4a2a; color: #555; }
        """)
        self._search_btn.clicked.connect(self._on_search)

        search_layout.addWidget(QLabel("曲名:", styleSheet="color: #888;"))
        search_layout.addWidget(self._title_input, 2)
        search_layout.addWidget(QLabel("アーティスト:", styleSheet="color: #888;"))
        search_layout.addWidget(self._artist_input, 1)
        search_layout.addWidget(QLabel("キー:", styleSheet="color: #888;"))
        search_layout.addWidget(self._key_combo)
        search_layout.addWidget(self._search_btn)
        layout.addWidget(search_bar)

        tab_bar = QWidget()
        tab_bar.setStyleSheet("background: #181818; border-bottom: 1px solid #2a2a2a;")
        tab_layout = QHBoxLayout(tab_bar)
        tab_layout.setContentsMargins(12, 0, 12, 0)
        tab_layout.setSpacing(0)

        self._lyrics_tab_btn = QPushButton("歌詞")
        self._doremi_tab_btn = QPushButton("ドレミ表記")
        for btn in [self._lyrics_tab_btn, self._doremi_tab_btn]:
            btn.setCheckable(True)
            btn.setStyleSheet("""
                QPushButton { background: transparent; border: none; border-bottom: 2px solid transparent;
                    color: #888; padding: 10px 20px; }
                QPushButton:checked { color: #1DB954; border-bottom-color: #1DB954; }
                QPushButton:hover { color: #ccc; }
            """)

        self._lyrics_tab_btn.setChecked(True)
        self._lyrics_tab_btn.clicked.connect(lambda: self._switch_tab(0))
        self._doremi_tab_btn.clicked.connect(lambda: self._switch_tab(1))

        tab_layout.addWidget(self._lyrics_tab_btn)
        tab_layout.addWidget(self._doremi_tab_btn)
        tab_layout.addStretch()
        layout.addWidget(tab_bar)

        self._lyrics_view = QTextEdit()
        self._lyrics_view.setReadOnly(True)
        self._lyrics_view.setPlaceholderText("曲名を入力して「検索」ボタンを押すと歌詞が表示されます。")
        self._lyrics_view.setStyleSheet("""
            QTextEdit { background: #141414; color: #ddd; border: none;
                font-size: 14px; line-height: 1.8; padding: 16px; }
        """)
        self._lyrics_view.setFont(QFont("", 13))
        layout.addWidget(self._lyrics_view)

        self._doremi_view = QTextEdit()
        self._doremi_view.setReadOnly(True)
        self._doremi_view.setPlaceholderText("歌詞を取得してからドレミ表記に変換します。")
        self._doremi_view.setStyleSheet(self._lyrics_view.styleSheet())
        self._doremi_view.setFont(QFont("", 13))
        self._doremi_view.setVisible(False)
        layout.addWidget(self._doremi_view)

    def _switch_tab(self, tab: int):
        self._lyrics_tab_btn.setChecked(tab == 0)
        self._doremi_tab_btn.setChecked(tab == 1)
        self._lyrics_view.setVisible(tab == 0)
        self._doremi_view.setVisible(tab == 1)

    def _on_search(self):
        title = self._title_input.text().strip()
        if not title:
            return
        artist = self._artist_input.text().strip()
        self._search_btn.setEnabled(False)
        self._lyrics_view.setPlaceholderText("検索中...")
        self.status_message.emit(f"歌詞検索中: {title}")

        self._api.search_lyrics(
            title=title,
            artist=artist,
            on_success=self._on_lyrics_found,
            on_error=self._on_lyrics_error,
        )

    def _on_lyrics_found(self, lyrics: LyricsData):
        from PySide6.QtCore import QMetaObject, Qt
        self._current_lyrics = lyrics
        self._invoke_on_main(lambda: self._display_lyrics(lyrics))

    def _on_lyrics_error(self, error: str):
        self._invoke_on_main(lambda: self._show_error(error))

    def _invoke_on_main(self, func):
        from PySide6.QtCore import QTimer
        QTimer.singleShot(0, func)

    def _display_lyrics(self, lyrics: LyricsData):
        self._search_btn.setEnabled(True)
        self._lyrics_view.setPlaceholderText("")
        self._lyrics_view.setPlainText(lyrics.get_full_text())

        key = self._key_combo.currentText()
        doremi_text = lyrics.generate_doremi_text(key)
        if not doremi_text:
            doremi_text = (
                f"【{lyrics.title}】のドレミ表記\n\n"
                "コード進行が含まれている歌詞の場合、\n"
                "自動的にドレミ表記に変換されます。\n\n"
                f"キー: {key}\n"
                f"ド={note_to_doremi('C')} レ={note_to_doremi('D')} "
                f"ミ={note_to_doremi('E')} ファ={note_to_doremi('F')}\n"
                f"ソ={note_to_doremi('G')} ラ={note_to_doremi('A')} シ={note_to_doremi('B')}"
            )
        self._doremi_view.setPlainText(doremi_text)
        self.status_message.emit(f"歌詞取得: {lyrics.title}")

    def _show_error(self, error: str):
        self._search_btn.setEnabled(True)
        self._lyrics_view.setPlainText(f"エラー: {error}")
        self.status_message.emit(f"歌詞取得エラー: {error}")

    def set_track(self, title: str, artist: str):
        self._title_input.setText(title)
        self._artist_input.setText(artist)
        self._on_search()
