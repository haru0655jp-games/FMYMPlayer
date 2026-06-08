import os
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QStatusBar, QLabel, QTextEdit, QSplitter,
    QFrame, QMenuBar, QMenu, QFileDialog, QMessageBox,
)
from PySide6.QtCore import Qt, QTimer, Signal, Slot
from PySide6.QtGui import QFont, QAction, QColor, QPalette, QDragEnterEvent, QDragLeaveEvent, QDropEvent, QIcon

AUDIO_EXTENSIONS = {".mp3", ".wav", ".ogg", ".m4a", ".flac", ".aac", ".wma", ".opus", ".mp4", ".webm"}

from .flat_panel import FlatPanel
from .youtube_panel import YouTubePanel
from .history_panel import HistoryPanel
from .lyrics_panel import LyricsPanel
from .playlist_panel import PlaylistPanel
from .player_panel import PlayerPanel
from .midi_panel import MidiPanel

from ..models.playlist import Playlist
from ..models.track import Track
from ..player.audio_player import AudioPlayer
from ..midi.midi_manager import MidiManager
from ..utils.logger import logger, AppLogger
from ..utils.settings import settings
from ..utils.file_manager import FileManager


APP_STYLE = """
QMainWindow { background: #121212; }
QWidget { background: #121212; color: #e0e0e0; font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif; }
QTabWidget::pane { border: none; background: #121212; }
QTabBar::tab {
    background: #1a1a1a; color: #888; padding: 10px 20px;
    border: none; border-bottom: 2px solid transparent;
    font-size: 12px;
}
QTabBar::tab:selected { color: #1DB954; border-bottom-color: #1DB954; background: #141414; }
QTabBar::tab:hover { color: #ccc; background: #1c1c1c; }
QScrollBar:vertical { background: #1a1a1a; width: 6px; }
QScrollBar::handle:vertical { background: #3a3a3a; border-radius: 3px; }
QScrollBar:horizontal { background: #1a1a1a; height: 6px; }
QScrollBar::handle:horizontal { background: #3a3a3a; border-radius: 3px; }
QStatusBar { background: #0a0a0a; color: #666; border-top: 1px solid #1e1e1e; }
QMenuBar { background: #0d0d0d; color: #ccc; border-bottom: 1px solid #1e1e1e; }
QMenuBar::item:selected { background: #1a1a1a; }
QMenu { background: #1a1a1a; color: #ddd; border: 1px solid #2a2a2a; }
QMenu::item:selected { background: #2a2a2a; }
"""


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self._playlist = Playlist()
        self._player = AudioPlayer()
        self._midi = MidiManager()
        self._current_track: Track | None = None
        self._shuffle = False
        self._repeat = False

        self._load_playlist()
        self._setup_ui()
        self._connect_signals()
        self._setup_logger_callback()
        self._setup_position_timer()
        self.setAcceptDrops(True)

        logger.info("FMYMPlayer 起動完了")

    def _setup_ui(self):
        self.setWindowTitle("FMYMPlayer")
        self.setMinimumSize(1100, 700)
        self.setStyleSheet(APP_STYLE)

        _icon_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "icon.png")
        if os.path.exists(_icon_path):
            self.setWindowIcon(QIcon(_icon_path))

        self._setup_menu()

        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.setHandleWidth(1)
        splitter.setStyleSheet("QSplitter::handle { background: #1e1e1e; }")

        main_area = QWidget()
        main_layout = QVBoxLayout(main_area)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self._tabs = QTabWidget()
        self._tabs.setDocumentMode(True)

        self._flat_panel = FlatPanel()
        self._youtube_panel = YouTubePanel()
        self._history_panel = HistoryPanel()
        self._lyrics_panel = LyricsPanel()
        self._playlist_panel = PlaylistPanel(self._playlist)
        self._midi_panel = MidiPanel(self._midi)

        self._tabs.addTab(self._flat_panel, "🎼 Flat")
        self._tabs.addTab(self._youtube_panel, "▶ YouTube")
        self._tabs.addTab(self._history_panel, "🕐 最近")
        self._tabs.addTab(self._lyrics_panel, "♪ 歌詞／ドレミ")
        self._tabs.addTab(self._playlist_panel, "📋 プレイリスト")
        self._tabs.addTab(self._midi_panel, "🎹 MIDI")

        main_layout.addWidget(self._tabs, 1)

        self._player_panel = PlayerPanel()
        main_layout.addWidget(self._player_panel)

        log_area = QWidget()
        log_layout = QVBoxLayout(log_area)
        log_layout.setContentsMargins(0, 0, 0, 0)
        log_layout.setSpacing(0)

        log_header = QWidget()
        log_header.setStyleSheet("background: #0d0d0d; border-top: 1px solid #1e1e1e;")
        log_header_layout = QHBoxLayout(log_header)
        log_header_layout.setContentsMargins(8, 4, 8, 4)
        log_lbl = QLabel("ログ")
        log_lbl.setStyleSheet("color: #555; font-size: 11px;")
        log_header_layout.addWidget(log_lbl)
        log_layout.addWidget(log_header)

        self._log_view = QTextEdit()
        self._log_view.setReadOnly(True)
        self._log_view.setMaximumHeight(100)
        self._log_view.setStyleSheet("""
            QTextEdit { background: #0a0a0a; color: #666; border: none;
                font-family: monospace; font-size: 11px; padding: 4px; }
        """)
        log_layout.addWidget(self._log_view)

        splitter.addWidget(main_area)
        splitter.addWidget(log_area)
        splitter.setSizes([600, 100])

        root_layout.addWidget(splitter)

        self._status_bar = self.statusBar()
        self._status_label = QLabel("準備完了")
        self._status_label.setStyleSheet("color: #888; padding: 0 8px;")
        self._status_bar.addWidget(self._status_label)

        self._drop_overlay = QLabel(central)
        self._drop_overlay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._drop_overlay.setText(
            "<span style='font-size:48px;'>🎵</span><br><br>"
            "<span style='font-size:18px; font-weight:bold;'>ここにドロップ</span><br>"
            "<span style='font-size:13px; color:#aaa;'>MP3 / WAV / FLAC / OGG / M4A など</span>"
        )
        self._drop_overlay.setTextFormat(Qt.TextFormat.RichText)
        self._drop_overlay.setStyleSheet("""
            QLabel {
                background: rgba(0, 0, 0, 0.82);
                color: #1DB954;
                border: 3px dashed #1DB954;
                border-radius: 16px;
                margin: 24px;
            }
        """)
        self._drop_overlay.setVisible(False)
        self._drop_overlay.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "_drop_overlay") and self.centralWidget():
            self._drop_overlay.setGeometry(self.centralWidget().rect())

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            paths = [u.toLocalFile() for u in event.mimeData().urls()]
            if any(os.path.splitext(p)[1].lower() in AUDIO_EXTENSIONS for p in paths):
                event.acceptProposedAction()
                self._drop_overlay.setGeometry(self.centralWidget().rect())
                self._drop_overlay.setVisible(True)
                self._drop_overlay.raise_()
                return
        event.ignore()

    def dragLeaveEvent(self, event: QDragLeaveEvent):
        self._drop_overlay.setVisible(False)
        super().dragLeaveEvent(event)

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):
        self._drop_overlay.setVisible(False)
        paths = [u.toLocalFile() for u in event.mimeData().urls()]
        audio_paths = [p for p in paths if os.path.splitext(p)[1].lower() in AUDIO_EXTENSIONS]

        if not audio_paths:
            event.ignore()
            return

        event.acceptProposedAction()
        added = 0
        first_track = None
        for path in audio_paths:
            track = self._make_local_track(path)
            if self._playlist.add(track):
                added += 1
                if first_track is None:
                    first_track = track
                logger.info(f"D&D 追加: {track.title}")

        self._playlist_panel.refresh()
        self._save_playlist()

        if added == 1 and first_track:
            self._set_status(f"追加: {first_track.title}")
        elif added > 1:
            self._set_status(f"{added} 曲をプレイリストに追加しました")
        else:
            self._set_status("すでにリストにある曲です")

        if first_track and not self._current_track:
            self._play_track(first_track)

    def _make_local_track(self, path: str) -> "Track":
        filename = os.path.basename(path)
        title = os.path.splitext(filename)[0]
        duration = 0
        try:
            import mutagen
            audio = mutagen.File(path)
            if audio and audio.info:
                duration = int(audio.info.length)
        except Exception:
            pass
        return Track(
            id=path,
            title=title,
            file_path=path,
            duration=duration,
            source="local",
        )

    def _setup_menu(self):
        menu_bar = self.menuBar()

        file_menu = menu_bar.addMenu("ファイル")

        open_action = QAction("ファイルを開く...", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self._open_local_file)
        file_menu.addAction(open_action)

        open_folder_action = QAction("フォルダを追加...", self)
        open_folder_action.setShortcut("Ctrl+Shift+O")
        open_folder_action.triggered.connect(self._open_local_folder)
        file_menu.addAction(open_folder_action)

        file_menu.addSeparator()

        save_log_action = QAction("ログを保存...", self)
        save_log_action.triggered.connect(self._save_log)
        file_menu.addAction(save_log_action)

        file_menu.addSeparator()

        quit_action = QAction("終了", self)
        quit_action.triggered.connect(self.close)
        file_menu.addAction(quit_action)

        player_menu = menu_bar.addMenu("プレイヤー")

        play_action = QAction("再生／一時停止", self)
        play_action.triggered.connect(self._on_play_pause)
        player_menu.addAction(play_action)

        next_action = QAction("次の曲", self)
        next_action.triggered.connect(self._on_next)
        player_menu.addAction(next_action)

        prev_action = QAction("前の曲", self)
        prev_action.triggered.connect(self._on_prev)
        player_menu.addAction(prev_action)

        help_menu = menu_bar.addMenu("ヘルプ")
        about_action = QAction("FMYMPlayer について", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    def _connect_signals(self):
        self._player_panel.play_pause_requested.connect(self._on_play_pause)
        self._player_panel.next_requested.connect(self._on_next)
        self._player_panel.prev_requested.connect(self._on_prev)
        self._player_panel.seek_requested.connect(self._on_seek)
        self._player_panel.volume_changed.connect(self._player.set_volume)
        self._player_panel.shuffle_toggled.connect(self._on_shuffle_toggle)
        self._player_panel.repeat_toggled.connect(self._on_repeat_toggle)

        self._youtube_panel.add_to_playlist.connect(self._add_track_to_playlist)
        self._youtube_panel.track_downloaded.connect(self._on_track_downloaded)
        self._youtube_panel.status_message.connect(self._set_status)

        self._flat_panel.status_message.connect(self._set_status)

        self._history_panel.play_track_requested.connect(self._play_track)
        self._history_panel.add_to_playlist.connect(self._add_track_to_playlist)
        self._history_panel.status_message.connect(self._set_status)

        self._lyrics_panel.status_message.connect(self._set_status)

        self._playlist_panel.play_track_requested.connect(self._play_from_playlist)
        self._playlist_panel.remove_track_requested.connect(self._remove_from_playlist)
        self._playlist_panel.clear_requested.connect(self._clear_playlist)

        self._midi_panel.status_message.connect(self._set_status)
        self._midi_panel.transport_action.connect(self._on_midi_transport)
        self._midi_panel.volume_from_midi.connect(self._on_midi_volume)

        self._player.set_position_callback(self._on_position_update)
        self._player.set_end_callback(self._on_track_end)

    def _setup_logger_callback(self):
        def log_callback(level: str, message: str):
            QTimer.singleShot(0, lambda: self._append_log(level, message))

        AppLogger.get_instance().set_ui_callback(log_callback)

    def _append_log(self, level: str, message: str):
        colors = {
            "DEBUG": "#555",
            "INFO": "#888",
            "WARNING": "#e6a817",
            "ERROR": "#e74c3c",
        }
        color = colors.get(level, "#888")
        self._log_view.append(
            f'<span style="color:{color};">{message}</span>'
        )
        scrollbar = self._log_view.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def _setup_position_timer(self):
        pass

    def _on_position_update(self, progress: float, position_sec: int):
        QTimer.singleShot(0, lambda: self._player_panel.update_position(progress, position_sec))

    def _on_track_end(self):
        QTimer.singleShot(0, self._handle_track_end)

    def _handle_track_end(self):
        if self._repeat and self._current_track:
            self._play_track(self._current_track)
        else:
            self._on_next()

    def _set_status(self, message: str):
        self._status_label.setText(message)

    def _add_track_to_playlist(self, track: Track):
        added = self._playlist.add(track)
        self._playlist_panel.refresh()
        self._save_playlist()
        if added:
            logger.info(f"プレイリストに追加: {track.title}")
            self._set_status(f"プレイリストに追加: {track.title}")
        else:
            self._set_status(f"すでにリストにあります: {track.title}")

    def _remove_from_playlist(self, track_id: str):
        self._playlist.remove(track_id)
        self._playlist_panel.refresh()
        self._save_playlist()

    def _clear_playlist(self):
        self._playlist.clear()
        self._save_playlist()

    def _play_from_playlist(self, index: int):
        self._playlist.set_current(index)
        track = self._playlist.get_current()
        if track:
            self._playlist_panel.highlight_current(index)
            self._play_track(track)

    def _play_track(self, track: Track):
        if not track.file_path or not os.path.exists(track.file_path):
            self._set_status(f"⚠ ファイル未ダウンロード: {track.title}")
            logger.warning(f"ファイルが見つかりません: {track.file_path}")
            return

        if self._player.load(track.file_path):
            self._player.play()
            self._current_track = track
            self._player_panel.set_track(track.title, track.artist, track.duration)
            self._player_panel.set_playing(True)
            self._history_panel.add_entry(track)
            self._set_status(f"再生中: {track.title}")
            logger.info(f"再生開始: {track.title}")

    def _on_play_pause(self):
        if not self._current_track:
            track = self._playlist.get_current()
            if track:
                self._play_track(track)
            return

        if self._player.is_playing():
            self._player.pause()
            self._player_panel.set_playing(False)
            self._set_status(f"一時停止: {self._current_track.title}")
        elif self._player.is_paused():
            self._player.resume()
            self._player_panel.set_playing(True)
            self._set_status(f"再生中: {self._current_track.title}")
        else:
            self._play_track(self._current_track)

    def _on_next(self):
        track = self._playlist.next(shuffle=self._shuffle)
        if track:
            idx = self._playlist._current_index
            self._playlist_panel.highlight_current(idx)
            self._play_track(track)
        else:
            self._player_panel.set_playing(False)

    def _on_prev(self):
        track = self._playlist.previous()
        if track:
            idx = self._playlist._current_index
            self._playlist_panel.highlight_current(idx)
            self._play_track(track)

    def _on_seek(self, position: int):
        self._player.seek(position)

    def _on_shuffle_toggle(self, enabled: bool):
        self._shuffle = enabled
        logger.info(f"シャッフル: {'ON' if enabled else 'OFF'}")

    def _on_repeat_toggle(self, enabled: bool):
        self._repeat = enabled
        logger.info(f"リピート: {'ON' if enabled else 'OFF'}")

    def _on_midi_transport(self, action: str):
        if action == "play_pause":
            self._on_play_pause()
        elif action == "next":
            self._on_next()
        elif action == "previous":
            self._on_prev()
        elif action == "stop":
            self._player.stop()
            self._player_panel.set_playing(False)
            self._set_status("停止（MIDI）")

    def _on_midi_volume(self, midi_value: int):
        vol = int(midi_value / 127 * 100)
        self._player.set_volume(vol)
        self._player_panel._volume_slider.setValue(vol)

    def _on_track_downloaded(self, track: Track):
        logger.info(f"ダウンロード完了: {track.title}")

    def _open_local_file(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "音楽ファイルを開く",
            os.path.expanduser("~"),
            "音楽ファイル (*.mp3 *.wav *.ogg *.m4a *.flac *.aac *.wma *.opus)",
        )
        if not paths:
            return
        first = None
        for path in paths:
            track = self._make_local_track(path)
            if self._playlist.add(track):
                if first is None:
                    first = track
        self._playlist_panel.refresh()
        self._save_playlist()
        if first:
            self._set_status(f"追加: {first.title}")
            if not self._current_track:
                self._play_track(first)

    def _open_local_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self,
            "フォルダを選択",
            os.path.expanduser("~"),
        )
        if not folder:
            return
        files = []
        for root, _, fnames in os.walk(folder):
            for fname in sorted(fnames):
                if os.path.splitext(fname)[1].lower() in AUDIO_EXTENSIONS:
                    files.append(os.path.join(root, fname))

        if not files:
            self._set_status("音楽ファイルが見つかりませんでした")
            return

        added = 0
        first = None
        for path in files:
            track = self._make_local_track(path)
            if self._playlist.add(track):
                added += 1
                if first is None:
                    first = track

        self._playlist_panel.refresh()
        self._save_playlist()
        self._set_status(f"フォルダから {added} 曲を追加しました")
        logger.info(f"フォルダ追加: {folder} ({added}曲)")
        if first and not self._current_track:
            self._play_track(first)

    def _save_log(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "ログを保存", "fmymplayer.log", "ログファイル (*.log *.txt)"
        )
        if path:
            AppLogger.get_instance().save_to_file(path)
            self._set_status(f"ログ保存: {path}")

    def _show_about(self):
        QMessageBox.about(
            self,
            "FMYMPlayer について",
            "<h2>FMYMPlayer</h2>"
            "<p>音源取得・スコアデータ処理・歌詞／ドレミ生成・<br>"
            "プレイリスト管理・音声再生を統合したデスクトップアプリ</p>"
            "<p><b>機能:</b></p>"
            "<ul>"
            "<li>Flat.io スコア検索</li>"
            "<li>YouTube 音源取得（MP3変換）</li>"
            "<li>歌詞取得・ドレミ表記変換</li>"
            "<li>プレイリスト管理（JSON永続化）</li>"
            "<li>音声再生エンジン（pygame.mixer）</li>"
            "<li>MIDIデバイス接続・トランスポートコントロール</li>"
            "</ul>"
            "<p><b>Stack:</b> Python 3.11 / PySide6 / pygame / yt-dlp / mido</p>",
        )

    def _load_playlist(self):
        data = FileManager.read_json(settings.get("playlist_file"))
        if data:
            self._playlist = Playlist.from_list(data)
            logger.info(f"プレイリスト読み込み: {len(self._playlist)} 曲")

    def _save_playlist(self):
        FileManager.write_json(
            settings.get("playlist_file"),
            self._playlist.to_list(),
        )

    def closeEvent(self, event):
        self._save_playlist()
        self._player.cleanup()
        self._midi.cleanup()
        logger.info("FMYMPlayer 終了")
        event.accept()
