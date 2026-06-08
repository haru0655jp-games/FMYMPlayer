import threading
import time
from typing import Callable, Optional
from ..utils.logger import logger


class MidiManager:
    """MIDIデバイス管理・入力イベント処理クラス"""

    def __init__(self):
        self._input_port = None
        self._output_port = None
        self._input_thread: Optional[threading.Thread] = None
        self._running = False
        self._mido = None
        self._available = False

        self._on_note_on: Optional[Callable[[int, int, int], None]] = None
        self._on_note_off: Optional[Callable[[int, int], None]] = None
        self._on_control_change: Optional[Callable[[int, int, int], None]] = None
        self._on_transport: Optional[Callable[[str], None]] = None

        self._transport_map: dict[int, str] = {
            60: "play_pause",
            59: "previous",
            62: "next",
            61: "stop",
        }
        self._cc_volume_channel = 7

        self._init_mido()

    def _init_mido(self):
        try:
            import mido
            self._mido = mido
            self._available = True
            logger.info("mido 初期化完了")
        except ImportError:
            logger.warning("mido がインストールされていません。pip install mido python-rtmidi")
            self._available = False

    def is_available(self) -> bool:
        return self._available

    def get_input_ports(self) -> list[str]:
        if not self._available:
            return []
        try:
            return list(self._mido.get_input_names())
        except Exception as e:
            logger.error(f"MIDI入力ポート取得エラー: {e}")
            return []

    def get_output_ports(self) -> list[str]:
        if not self._available:
            return []
        try:
            return list(self._mido.get_output_names())
        except Exception as e:
            logger.error(f"MIDI出力ポート取得エラー: {e}")
            return []

    def connect_input(self, port_name: str) -> bool:
        if not self._available:
            return False
        self.disconnect_input()
        try:
            self._input_port = self._mido.open_input(port_name)
            self._running = True
            self._input_thread = threading.Thread(
                target=self._input_loop, daemon=True
            )
            self._input_thread.start()
            logger.info(f"MIDI入力接続: {port_name}")
            return True
        except Exception as e:
            logger.error(f"MIDI入力接続エラー ({port_name}): {e}")
            return False

    def connect_output(self, port_name: str) -> bool:
        if not self._available:
            return False
        self.disconnect_output()
        try:
            self._output_port = self._mido.open_output(port_name)
            logger.info(f"MIDI出力接続: {port_name}")
            return True
        except Exception as e:
            logger.error(f"MIDI出力接続エラー ({port_name}): {e}")
            return False

    def disconnect_input(self):
        self._running = False
        if self._input_port:
            try:
                self._input_port.close()
            except Exception:
                pass
            self._input_port = None
            logger.info("MIDI入力切断")

    def disconnect_output(self):
        if self._output_port:
            try:
                self._output_port.close()
            except Exception:
                pass
            self._output_port = None
            logger.info("MIDI出力切断")

    def is_input_connected(self) -> bool:
        return self._input_port is not None and not self._input_port.closed

    def is_output_connected(self) -> bool:
        return self._output_port is not None and not self._output_port.closed

    def send_note_on(self, note: int, velocity: int = 64, channel: int = 0):
        if not self.is_output_connected():
            return
        try:
            msg = self._mido.Message("note_on", note=note, velocity=velocity, channel=channel)
            self._output_port.send(msg)
        except Exception as e:
            logger.error(f"MIDI note_on 送信エラー: {e}")

    def send_note_off(self, note: int, channel: int = 0):
        if not self.is_output_connected():
            return
        try:
            msg = self._mido.Message("note_off", note=note, velocity=0, channel=channel)
            self._output_port.send(msg)
        except Exception as e:
            logger.error(f"MIDI note_off 送信エラー: {e}")

    def send_control_change(self, control: int, value: int, channel: int = 0):
        if not self.is_output_connected():
            return
        try:
            msg = self._mido.Message("control_change", control=control, value=value, channel=channel)
            self._output_port.send(msg)
        except Exception as e:
            logger.error(f"MIDI CC 送信エラー: {e}")

    def set_transport_note(self, action: str, note: int):
        for k, v in list(self._transport_map.items()):
            if v == action:
                del self._transport_map[k]
                break
        self._transport_map[note] = action

    def set_on_note_on(self, cb: Callable[[int, int, int], None]):
        self._on_note_on = cb

    def set_on_note_off(self, cb: Callable[[int, int], None]):
        self._on_note_off = cb

    def set_on_control_change(self, cb: Callable[[int, int, int], None]):
        self._on_control_change = cb

    def set_on_transport(self, cb: Callable[[str], None]):
        self._on_transport = cb

    def _input_loop(self):
        logger.info("MIDI入力ループ開始")
        try:
            for msg in self._input_port:
                if not self._running:
                    break
                self._handle_message(msg)
        except Exception as e:
            if self._running:
                logger.error(f"MIDI入力ループエラー: {e}")
        logger.info("MIDI入力ループ終了")

    def _handle_message(self, msg):
        try:
            logger.debug(f"MIDI受信: {msg}")

            if msg.type == "note_on" and msg.velocity > 0:
                if self._on_note_on:
                    self._on_note_on(msg.channel, msg.note, msg.velocity)

                action = self._transport_map.get(msg.note)
                if action and self._on_transport:
                    self._on_transport(action)

            elif msg.type == "note_off" or (msg.type == "note_on" and msg.velocity == 0):
                if self._on_note_off:
                    self._on_note_off(msg.channel, msg.note)

            elif msg.type == "control_change":
                if self._on_control_change:
                    self._on_control_change(msg.channel, msg.control, msg.value)

        except Exception as e:
            logger.error(f"MIDIメッセージ処理エラー: {e}")

    def cleanup(self):
        self.disconnect_input()
        self.disconnect_output()
