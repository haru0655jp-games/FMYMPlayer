from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QFrame, QTextEdit, QGroupBox, QGridLayout,
    QSpinBox, QAbstractItemView,
)
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QFont


class MidiPanel(QWidget):
    status_message = Signal(str)
    transport_action = Signal(str)
    volume_from_midi = Signal(int)

    def __init__(self, midi_manager, parent=None):
        super().__init__(parent)
        self._midi = midi_manager
        self._refresh_timer = QTimer(self)
        self._refresh_timer.timeout.connect(self._update_port_status)
        self._setup_ui()
        self._connect_midi_callbacks()
        self._refresh_timer.start(3000)
        QTimer.singleShot(200, self._populate_ports)

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QWidget()
        header.setStyleSheet("background: #1a1a1a;")
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(12, 10, 12, 10)
        title = QLabel("MIDI デバイス接続")
        title.setFont(QFont("", 12, QFont.Weight.Bold))
        title.setStyleSheet("color: #e0e0e0;")

        self._refresh_btn = QPushButton("🔄 更新")
        self._refresh_btn.setStyleSheet("""
            QPushButton { background: transparent; border: 1px solid #444;
                border-radius: 4px; color: #aaa; padding: 4px 12px; font-size: 11px; }
            QPushButton:hover { border-color: #1DB954; color: #1DB954; }
        """)
        self._refresh_btn.clicked.connect(self._populate_ports)

        h_layout.addWidget(title)
        h_layout.addStretch()
        h_layout.addWidget(self._refresh_btn)
        layout.addWidget(header)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("border-top: 1px solid #2a2a2a;")
        layout.addWidget(sep)

        scroll_area = QWidget()
        scroll_area.setStyleSheet("background: #141414;")
        scroll_layout = QVBoxLayout(scroll_area)
        scroll_layout.setContentsMargins(16, 16, 16, 16)
        scroll_layout.setSpacing(16)

        if not self._midi.is_available():
            warn = QLabel(
                "⚠ mido / python-rtmidi が利用できません\n\n"
                "setup.bat を実行してパッケージをインストールしてください。"
            )
            warn.setAlignment(Qt.AlignmentFlag.AlignCenter)
            warn.setStyleSheet("color: #e6a817; font-size: 13px; padding: 40px;")
            scroll_layout.addWidget(warn)
            layout.addWidget(scroll_area, 1)
            return

        in_group = self._make_port_group(
            "🎹 MIDI 入力（接続）",
            is_input=True,
        )
        scroll_layout.addWidget(in_group)

        out_group = self._make_port_group(
            "🔊 MIDI 出力（送信）",
            is_input=False,
        )
        scroll_layout.addWidget(out_group)

        transport_group = QGroupBox("トランスポートコントロール（ノートマッピング）")
        transport_group.setStyleSheet("""
            QGroupBox { color: #aaa; border: 1px solid #2a2a2a; border-radius: 6px;
                margin-top: 8px; padding-top: 12px; font-size: 12px; }
            QGroupBox::title { subcontrol-origin: margin; left: 10px; }
        """)
        t_layout = QGridLayout(transport_group)
        t_layout.setSpacing(8)

        self._note_spins: dict[str, QSpinBox] = {}
        rows = [
            ("再生/一時停止", "play_pause", 60),
            ("前の曲", "previous", 59),
            ("次の曲", "next", 62),
            ("停止", "stop", 61),
        ]
        for i, (label, action, default_note) in enumerate(rows):
            lbl = QLabel(label)
            lbl.setStyleSheet("color: #ccc;")
            spin = QSpinBox()
            spin.setRange(0, 127)
            spin.setValue(default_note)
            spin.setFixedWidth(70)
            spin.setStyleSheet("""
                QSpinBox { background: #2a2a2a; border: 1px solid #3a3a3a;
                    border-radius: 4px; color: #ddd; padding: 4px 6px; }
            """)
            note_lbl = QLabel(f"({self._note_name(default_note)})")
            note_lbl.setStyleSheet("color: #666; font-size: 11px;")
            spin.valueChanged.connect(
                lambda v, a=action, nl=note_lbl: self._on_note_map_changed(v, a, nl)
            )
            t_layout.addWidget(lbl, i, 0)
            t_layout.addWidget(spin, i, 1)
            t_layout.addWidget(note_lbl, i, 2)
            self._note_spins[action] = spin

        scroll_layout.addWidget(transport_group)

        log_group = QGroupBox("MIDI ログ")
        log_group.setStyleSheet(transport_group.styleSheet())
        log_inner = QVBoxLayout(log_group)

        self._midi_log = QTextEdit()
        self._midi_log.setReadOnly(True)
        self._midi_log.setMaximumHeight(160)
        self._midi_log.setStyleSheet("""
            QTextEdit { background: #0a0a0a; color: #888; border: none;
                font-family: monospace; font-size: 11px; padding: 6px; }
        """)
        self._midi_log.setPlaceholderText("MIDIメッセージがここに表示されます...")

        clear_log_btn = QPushButton("ログを消去")
        clear_log_btn.setStyleSheet("""
            QPushButton { background: transparent; border: 1px solid #333;
                border-radius: 4px; color: #666; padding: 3px 10px; font-size: 11px; }
            QPushButton:hover { color: #aaa; border-color: #555; }
        """)
        clear_log_btn.clicked.connect(self._midi_log.clear)
        log_inner.addWidget(self._midi_log)
        log_inner.addWidget(clear_log_btn, 0, Qt.AlignmentFlag.AlignRight)
        scroll_layout.addWidget(log_group)

        scroll_layout.addStretch()
        layout.addWidget(scroll_area, 1)

    def _make_port_group(self, title: str, is_input: bool) -> QGroupBox:
        grp = QGroupBox(title)
        grp.setStyleSheet("""
            QGroupBox { color: #aaa; border: 1px solid #2a2a2a; border-radius: 6px;
                margin-top: 8px; padding-top: 12px; font-size: 12px; }
            QGroupBox::title { subcontrol-origin: margin; left: 10px; }
        """)
        row = QHBoxLayout(grp)
        row.setSpacing(8)

        combo = QComboBox()
        combo.setStyleSheet("""
            QComboBox { background: #2a2a2a; border: 1px solid #3a3a3a;
                border-radius: 4px; color: #ddd; padding: 6px 10px; }
            QComboBox::drop-down { border: none; }
            QComboBox QAbstractItemView { background: #2a2a2a; color: #ddd; border: 1px solid #3a3a3a; }
        """)
        combo.addItem("ポートを選択...")

        connect_btn = QPushButton("接続")
        connect_btn.setFixedWidth(72)
        connect_btn.setStyleSheet("""
            QPushButton { background: #1DB954; border: none; border-radius: 4px;
                color: white; padding: 6px 12px; font-weight: bold; }
            QPushButton:hover { background: #1ed760; }
            QPushButton:disabled { background: #1a4a2a; color: #555; }
        """)

        disconnect_btn = QPushButton("切断")
        disconnect_btn.setFixedWidth(72)
        disconnect_btn.setEnabled(False)
        disconnect_btn.setStyleSheet("""
            QPushButton { background: transparent; border: 1px solid #e74c3c;
                border-radius: 4px; color: #e74c3c; padding: 6px 12px; }
            QPushButton:hover { background: #2a1a1a; }
            QPushButton:disabled { border-color: #333; color: #444; }
        """)

        status_dot = QLabel("●")
        status_dot.setStyleSheet("color: #333; font-size: 16px;")

        connect_btn.clicked.connect(
            lambda: self._on_connect(combo, connect_btn, disconnect_btn, status_dot, is_input)
        )
        disconnect_btn.clicked.connect(
            lambda: self._on_disconnect(connect_btn, disconnect_btn, status_dot, is_input)
        )

        row.addWidget(combo, 1)
        row.addWidget(connect_btn)
        row.addWidget(disconnect_btn)
        row.addWidget(status_dot)

        if is_input:
            self._input_combo = combo
            self._input_connect_btn = connect_btn
            self._input_disconnect_btn = disconnect_btn
            self._input_status_dot = status_dot
        else:
            self._output_combo = combo
            self._output_connect_btn = connect_btn
            self._output_disconnect_btn = disconnect_btn
            self._output_status_dot = status_dot

        return grp

    def _populate_ports(self):
        if not self._midi.is_available():
            return

        current_in = self._input_combo.currentText()
        self._input_combo.clear()
        self._input_combo.addItem("ポートを選択...")
        for name in self._midi.get_input_ports():
            self._input_combo.addItem(name)
        idx = self._input_combo.findText(current_in)
        if idx >= 0:
            self._input_combo.setCurrentIndex(idx)

        current_out = self._output_combo.currentText()
        self._output_combo.clear()
        self._output_combo.addItem("ポートを選択...")
        for name in self._midi.get_output_ports():
            self._output_combo.addItem(name)
        idx = self._output_combo.findText(current_out)
        if idx >= 0:
            self._output_combo.setCurrentIndex(idx)

        in_count = self._input_combo.count() - 1
        out_count = self._output_combo.count() - 1
        self.status_message.emit(
            f"MIDI: 入力 {in_count} 件 / 出力 {out_count} 件"
        )

    def _on_connect(self, combo, connect_btn, disconnect_btn, dot, is_input: bool):
        name = combo.currentText()
        if name == "ポートを選択..." or not name:
            return

        if is_input:
            ok = self._midi.connect_input(name)
        else:
            ok = self._midi.connect_output(name)

        if ok:
            connect_btn.setEnabled(False)
            disconnect_btn.setEnabled(True)
            combo.setEnabled(False)
            dot.setStyleSheet("color: #1DB954; font-size: 16px;")
            self._log(f"接続: {name}")
            self.status_message.emit(f"MIDI 接続: {name}")
        else:
            dot.setStyleSheet("color: #e74c3c; font-size: 16px;")
            self._log(f"接続失敗: {name}")
            self.status_message.emit(f"MIDI 接続失敗: {name}")

    def _on_disconnect(self, connect_btn, disconnect_btn, dot, is_input: bool):
        if is_input:
            self._midi.disconnect_input()
        else:
            self._midi.disconnect_output()
        connect_btn.setEnabled(True)
        disconnect_btn.setEnabled(False)
        if hasattr(self, "_input_combo"):
            self._input_combo.setEnabled(True)
        if hasattr(self, "_output_combo"):
            self._output_combo.setEnabled(True)
        dot.setStyleSheet("color: #333; font-size: 16px;")
        self._log("切断しました")
        self.status_message.emit("MIDI 切断")

    def _on_note_map_changed(self, note: int, action: str, note_lbl: QLabel):
        self._midi.set_transport_note(action, note)
        note_lbl.setText(f"({self._note_name(note)})")

    def _update_port_status(self):
        if not self._midi.is_available():
            return
        if self._midi.is_input_connected():
            self._input_status_dot.setStyleSheet("color: #1DB954; font-size: 16px;")
        else:
            self._input_status_dot.setStyleSheet("color: #333; font-size: 16px;")
            self._input_connect_btn.setEnabled(True)
            self._input_disconnect_btn.setEnabled(False)
            self._input_combo.setEnabled(True)

    def _connect_midi_callbacks(self):
        if not self._midi.is_available():
            return

        def on_note_on(channel: int, note: int, velocity: int):
            QTimer.singleShot(
                0,
                lambda: self._log(
                    f"Note On  ch={channel+1:2d} note={note:3d} ({self._note_name(note)}) vel={velocity}"
                ),
            )

        def on_note_off(channel: int, note: int):
            QTimer.singleShot(
                0, lambda: self._log(f"Note Off ch={channel+1:2d} note={note:3d}")
            )

        def on_cc(channel: int, control: int, value: int):
            QTimer.singleShot(
                0,
                lambda: self._log(f"CC       ch={channel+1:2d} cc={control:3d} val={value}"),
            )
            if control == 7:
                QTimer.singleShot(0, lambda: self.volume_from_midi.emit(value))

        def on_transport(action: str):
            action_labels = {
                "play_pause": "再生/一時停止",
                "previous": "前の曲",
                "next": "次の曲",
                "stop": "停止",
            }
            label = action_labels.get(action, action)
            QTimer.singleShot(0, lambda: self._log(f"→ トランスポート: {label}"))
            QTimer.singleShot(0, lambda: self.transport_action.emit(action))

        self._midi.set_on_note_on(on_note_on)
        self._midi.set_on_note_off(on_note_off)
        self._midi.set_on_control_change(on_cc)
        self._midi.set_on_transport(on_transport)

    def _log(self, text: str):
        from datetime import datetime
        ts = datetime.now().strftime("%H:%M:%S")
        self._midi_log.append(f'<span style="color:#555;">[{ts}]</span> {text}')
        sb = self._midi_log.verticalScrollBar()
        sb.setValue(sb.maximum())

    @staticmethod
    def _note_name(note: int) -> str:
        names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
        return f"{names[note % 12]}{note // 12 - 1}"
