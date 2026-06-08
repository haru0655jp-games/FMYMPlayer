from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QListWidget, QListWidgetItem, QFrame, QAbstractItemView,
    QTextBrowser,
)
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QFont
from ..models.score import Score
from ..api.flat_api import FlatAPI


class FlatPanel(QWidget):
    status_message = Signal(str)
    score_selected = Signal(Score)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._api = FlatAPI()
        self._scores: list[Score] = []
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QWidget()
        header.setStyleSheet("background: #1a1a1a;")
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(12, 10, 12, 10)

        title = QLabel("Flat スコア検索")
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
        self._search_input.setPlaceholderText("曲名・作曲者名で検索...")
        self._search_input.setStyleSheet("""
            QLineEdit { background: #2a2a2a; border: 1px solid #3a3a3a; border-radius: 4px;
                color: #ddd; padding: 8px 12px; font-size: 13px; }
            QLineEdit:focus { border-color: #1DB954; }
        """)
        self._search_input.returnPressed.connect(self._on_search)

        self._search_btn = QPushButton("検索")
        self._search_btn.setStyleSheet("""
            QPushButton { background: #1DB954; border: none; border-radius: 4px;
                color: white; padding: 8px 20px; font-weight: bold; }
            QPushButton:hover { background: #1ed760; }
            QPushButton:disabled { background: #1a4a2a; color: #555; }
        """)
        self._search_btn.clicked.connect(self._on_search)

        search_layout.addWidget(self._search_input, 1)
        search_layout.addWidget(self._search_btn)
        layout.addWidget(search_bar)

        content_layout = QHBoxLayout()
        content_layout.setSpacing(0)

        self._result_list = QListWidget()
        self._result_list.setStyleSheet("""
            QListWidget { background: #141414; border: none; color: #ddd; }
            QListWidget::item { padding: 2px; border-bottom: 1px solid #1e1e1e; }
            QListWidget::item:selected { background: #1e3a2a; }
            QListWidget::item:hover { background: #1c1c1c; }
        """)
        self._result_list.setMinimumWidth(260)
        self._result_list.setMaximumWidth(320)
        self._result_list.currentItemChanged.connect(self._on_item_selected)

        self._empty_label = QLabel(
            "曲名を入力して「検索」を押してください。\n\n"
            "Flat.io API キーが api_key.txt に\n"
            "設定されている場合、楽譜が検索できます。"
        )
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_label.setStyleSheet("color: #555; padding: 20px;")

        self._detail_view = QTextBrowser()
        self._detail_view.setOpenExternalLinks(True)
        self._detail_view.setStyleSheet("""
            QTextBrowser { background: #141414; color: #ddd; border: none;
                padding: 16px; font-size: 13px; }
        """)
        self._detail_view.setPlaceholderText("楽曲を選択すると詳細が表示されます。")

        vdiv = QFrame()
        vdiv.setFrameShape(QFrame.Shape.VLine)
        vdiv.setStyleSheet("border-left: 1px solid #2a2a2a;")

        left_container = QWidget()
        left_layout = QVBoxLayout(left_container)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(0)
        left_layout.addWidget(self._result_list)
        left_layout.addWidget(self._empty_label)

        content_layout.addWidget(left_container)
        content_layout.addWidget(vdiv)
        content_layout.addWidget(self._detail_view, 1)
        layout.addLayout(content_layout, 1)

        self._result_list.setVisible(False)

    def _on_search(self):
        query = self._search_input.text().strip()
        if not query:
            return
        self._search_btn.setEnabled(False)
        self._empty_label.setText("検索中...")
        self.status_message.emit(f"Flat 検索中: {query}")

        self._api.search_scores(
            query=query,
            on_success=self._on_results,
            on_error=self._on_error,
        )

    def _on_results(self, scores: list[Score]):
        from PySide6.QtCore import QTimer
        self._scores = scores
        QTimer.singleShot(0, self._display_results)

    def _display_results(self):
        self._search_btn.setEnabled(True)
        self._result_list.clear()

        if not self._scores:
            self._empty_label.setText("検索結果が見つかりませんでした。")
            self._result_list.setVisible(False)
            self._empty_label.setVisible(True)
            return

        self._result_list.setVisible(True)
        self._empty_label.setVisible(False)

        for score in self._scores:
            item_w = ScoreListItem(score)
            list_item = QListWidgetItem(self._result_list)
            list_item.setSizeHint(item_w.sizeHint())
            self._result_list.addItem(list_item)
            self._result_list.setItemWidget(list_item, item_w)

        self.status_message.emit(f"検索結果: {len(self._scores)} 件")

    def _on_item_selected(self, current: QListWidgetItem, _):
        if current is None:
            return
        row = self._result_list.row(current)
        if 0 <= row < len(self._scores):
            score = self._scores[row]
            self._show_detail(score)
            self.score_selected.emit(score)

    def _show_detail(self, score: Score):
        tags_html = "".join(
            f'<span style="background:#1e3a2a;color:#1DB954;border-radius:3px;'
            f'padding:2px 6px;margin:2px;display:inline-block;">{t}</span>'
            for t in score.tags
        ) if score.tags else "なし"

        url_html = (
            f'<a href="{score.score_url}" style="color:#1DB954;">楽譜を開く</a>'
            if score.score_url else ""
        )

        html = f"""
        <div style="font-family: sans-serif; color: #ddd;">
            <h2 style="color: #e0e0e0; margin-bottom: 4px;">{score.title}</h2>
            <p style="color: #999; margin-top: 0;">{score.artist or "作曲者不明"}</p>
            <hr style="border-color: #2a2a2a;">
            <p><b>説明:</b><br>{score.description or "（なし）"}</p>
            <p><b>タグ:</b><br>{tags_html}</p>
            <p>{url_html}</p>
        </div>
        """
        self._detail_view.setHtml(html)

    def _on_error(self, error: str):
        from PySide6.QtCore import QTimer
        QTimer.singleShot(0, lambda: self._show_error(error))

    def _show_error(self, error: str):
        self._search_btn.setEnabled(True)
        self._empty_label.setText(f"エラー: {error}")
        self._result_list.setVisible(False)
        self._empty_label.setVisible(True)
        self.status_message.emit(f"Flat 検索エラー: {error}")


class ScoreListItem(QWidget):
    def __init__(self, score: Score, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(3)

        title = QLabel(score.title)
        title.setStyleSheet("color: #ddd; font-size: 12px; font-weight: bold;")
        title.setWordWrap(True)

        artist = QLabel(score.artist or "作曲者不明")
        artist.setStyleSheet("color: #888; font-size: 11px;")

        layout.addWidget(title)
        layout.addWidget(artist)
