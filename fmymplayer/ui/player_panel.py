from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QSlider, QFrame, QSizePolicy,
)
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QFont


class PlayerPanel(QWidget):
    play_pause_requested = Signal()
    next_requested = Signal()
    prev_requested = Signal()
    seek_requested = Signal(int)
    volume_changed = Signal(int)
    shuffle_toggled = Signal(bool)
    repeat_toggled = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._duration = 0
        self._is_playing = False
        self._shuffle = False
        self._repeat = False
        self._seeking = False
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(6)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("border-top: 1px solid #3a3a3a;")
        layout.addWidget(sep)

        self._title_label = QLabel("再生なし")
        self._title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._title_label.setFont(QFont("", 11, QFont.Weight.Bold))
        self._title_label.setStyleSheet("color: #e0e0e0;")
        layout.addWidget(self._title_label)

        self._artist_label = QLabel("")
        self._artist_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._artist_label.setStyleSheet("color: #999;")
        layout.addWidget(self._artist_label)

        seek_row = QHBoxLayout()
        self._time_label = QLabel("0:00")
        self._time_label.setStyleSheet("color: #aaa; font-size: 11px;")
        self._seek_slider = QSlider(Qt.Orientation.Horizontal)
        self._seek_slider.setRange(0, 1000)
        self._seek_slider.setStyleSheet("""
            QSlider::groove:horizontal { height: 4px; background: #3a3a3a; border-radius: 2px; }
            QSlider::handle:horizontal { width: 12px; height: 12px; margin: -4px 0;
                background: #1DB954; border-radius: 6px; }
            QSlider::sub-page:horizontal { background: #1DB954; border-radius: 2px; }
        """)
        self._total_label = QLabel("0:00")
        self._total_label.setStyleSheet("color: #aaa; font-size: 11px;")
        seek_row.addWidget(self._time_label)
        seek_row.addWidget(self._seek_slider)
        seek_row.addWidget(self._total_label)
        layout.addLayout(seek_row)

        ctrl_row = QHBoxLayout()
        ctrl_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ctrl_row.setSpacing(12)

        self._shuffle_btn = QPushButton("⇄")
        self._shuffle_btn.setCheckable(True)
        self._shuffle_btn.setFixedSize(36, 36)
        self._shuffle_btn.setToolTip("シャッフル")

        self._prev_btn = QPushButton("⏮")
        self._prev_btn.setFixedSize(40, 40)
        self._prev_btn.setToolTip("前の曲")

        self._play_btn = QPushButton("▶")
        self._play_btn.setFixedSize(52, 52)
        font = QFont()
        font.setPointSize(16)
        self._play_btn.setFont(font)
        self._play_btn.setStyleSheet("""
            QPushButton {
                background: #1DB954; border-radius: 26px; color: white; border: none;
            }
            QPushButton:hover { background: #1ed760; }
            QPushButton:pressed { background: #169c46; }
        """)

        self._next_btn = QPushButton("⏭")
        self._next_btn.setFixedSize(40, 40)
        self._next_btn.setToolTip("次の曲")

        self._repeat_btn = QPushButton("↻")
        self._repeat_btn.setCheckable(True)
        self._repeat_btn.setFixedSize(36, 36)
        self._repeat_btn.setToolTip("リピート")

        for btn in [self._shuffle_btn, self._prev_btn, self._next_btn, self._repeat_btn]:
            btn.setStyleSheet("""
                QPushButton { background: transparent; border: 1px solid #444;
                    border-radius: 18px; color: #bbb; font-size: 14px; }
                QPushButton:hover { background: #2a2a2a; color: white; }
                QPushButton:checked { color: #1DB954; border-color: #1DB954; }
            """)

        ctrl_row.addWidget(self._shuffle_btn)
        ctrl_row.addWidget(self._prev_btn)
        ctrl_row.addWidget(self._play_btn)
        ctrl_row.addWidget(self._next_btn)
        ctrl_row.addWidget(self._repeat_btn)
        layout.addLayout(ctrl_row)

        vol_row = QHBoxLayout()
        vol_label = QLabel("🔊")
        vol_label.setStyleSheet("color: #aaa;")
        self._volume_slider = QSlider(Qt.Orientation.Horizontal)
        self._volume_slider.setRange(0, 100)
        self._volume_slider.setValue(80)
        self._volume_slider.setFixedWidth(120)
        self._volume_slider.setStyleSheet("""
            QSlider::groove:horizontal { height: 3px; background: #3a3a3a; border-radius: 1px; }
            QSlider::handle:horizontal { width: 10px; height: 10px; margin: -3px 0;
                background: #aaa; border-radius: 5px; }
            QSlider::sub-page:horizontal { background: #888; border-radius: 1px; }
        """)
        self._vol_pct_label = QLabel("80%")
        self._vol_pct_label.setStyleSheet("color: #888; font-size: 11px;")
        vol_row.addStretch()
        vol_row.addWidget(vol_label)
        vol_row.addWidget(self._volume_slider)
        vol_row.addWidget(self._vol_pct_label)
        layout.addLayout(vol_row)

        self._play_btn.clicked.connect(self.play_pause_requested)
        self._prev_btn.clicked.connect(self.prev_requested)
        self._next_btn.clicked.connect(self.next_requested)
        self._shuffle_btn.toggled.connect(self._on_shuffle)
        self._repeat_btn.toggled.connect(self._on_repeat)
        self._volume_slider.valueChanged.connect(self._on_volume)
        self._seek_slider.sliderPressed.connect(lambda: setattr(self, "_seeking", True))
        self._seek_slider.sliderReleased.connect(self._on_seek_released)

    def _on_shuffle(self, checked: bool):
        self._shuffle = checked
        self.shuffle_toggled.emit(checked)

    def _on_repeat(self, checked: bool):
        self._repeat = checked
        self.repeat_toggled.emit(checked)

    def _on_volume(self, val: int):
        self._vol_pct_label.setText(f"{val}%")
        self.volume_changed.emit(val)

    def _on_seek_released(self):
        self._seeking = False
        if self._duration > 0:
            pos = int(self._seek_slider.value() / 1000 * self._duration)
            self.seek_requested.emit(pos)

    def set_track(self, title: str, artist: str, duration: int):
        self._title_label.setText(title)
        self._artist_label.setText(artist)
        self._duration = duration
        self._total_label.setText(self._fmt(duration))
        self._seek_slider.setValue(0)
        self._time_label.setText("0:00")

    def update_position(self, progress: float, position_sec: int):
        if not self._seeking:
            self._seek_slider.setValue(int(progress * 1000))
            self._time_label.setText(self._fmt(position_sec))

    def set_playing(self, playing: bool):
        self._is_playing = playing
        self._play_btn.setText("⏸" if playing else "▶")

    def _fmt(self, seconds: int) -> str:
        m = seconds // 60
        s = seconds % 60
        return f"{m}:{s:02d}"
