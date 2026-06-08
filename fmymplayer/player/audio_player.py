import os
import threading
import time
from typing import Callable, Optional
from ..utils.logger import logger

_STARTUP_GRACE = 1.5


class AudioPlayer:
    def __init__(self):
        self._initialized = False
        self._current_file: Optional[str] = None
        self._is_playing = False
        self._is_paused = False
        self._volume = 80
        self._duration = 0
        self._position = 0
        self._position_callback: Optional[Callable[[float, int], None]] = None
        self._end_callback: Optional[Callable[[], None]] = None
        self._thread_lock = threading.Lock()
        self._current_thread_id = 0
        self._mixer = None
        self._music = None
        self._start_time = 0.0
        self._paused_pos = 0

        self._init_pygame()

    def _init_pygame(self):
        try:
            import pygame
            pygame.mixer.pre_init(frequency=44100, size=-16, channels=2, buffer=2048)
            pygame.mixer.init()
            self._mixer = pygame.mixer
            self._music = pygame.mixer.music
            self._initialized = True
            logger.info("pygame.mixer 初期化完了")
        except Exception as e:
            logger.error(f"pygame.mixer 初期化エラー: {e}")
            self._initialized = False

    def set_position_callback(self, callback: Callable[[float, int], None]):
        self._position_callback = callback

    def set_end_callback(self, callback: Callable[[], None]):
        self._end_callback = callback

    def load(self, filepath: str) -> bool:
        if not self._initialized:
            logger.error("pygame.mixer が初期化されていません")
            return False
        if not os.path.exists(filepath):
            logger.error(f"ファイルが見つかりません: {filepath}")
            return False

        try:
            self._stop_tracking()
            self._music.stop()
            self._music.load(filepath)
            self._current_file = filepath
            self._position = 0
            self._is_playing = False
            self._is_paused = False

            try:
                import mutagen
                audio = mutagen.File(filepath)
                self._duration = int(audio.info.length) if audio and audio.info else 0
            except Exception:
                self._duration = 0

            logger.info(f"音源ロード: {os.path.basename(filepath)} ({self._duration}s)")
            return True
        except Exception as e:
            logger.error(f"音源ロードエラー: {e}")
            return False

    def play(self) -> bool:
        if not self._initialized or not self._current_file:
            return False
        try:
            self._stop_tracking()
            self._music.play()
            self._music.set_volume(self._volume / 100.0)
            self._is_playing = True
            self._is_paused = False
            self._start_time = time.time()
            self._paused_pos = 0
            self._position = 0
            self._start_position_tracking()
            logger.info("再生開始")
            return True
        except Exception as e:
            logger.error(f"再生エラー: {e}")
            return False

    def pause(self):
        if self._is_playing and not self._is_paused:
            try:
                self._music.pause()
            except Exception:
                pass
            self._is_paused = True
            self._paused_pos = self._position
            logger.info("一時停止")

    def resume(self):
        if self._is_paused:
            try:
                self._music.unpause()
            except Exception:
                pass
            self._is_paused = False
            self._start_time = time.time() - self._paused_pos
            logger.info("再開")

    def stop(self):
        self._stop_tracking()
        if self._initialized:
            try:
                self._music.stop()
            except Exception:
                pass
        self._is_playing = False
        self._is_paused = False
        self._position = 0

    def toggle_pause(self):
        if self._is_paused:
            self.resume()
        else:
            self.pause()

    def seek(self, position_seconds: int):
        if not self._initialized or not self._current_file:
            return
        try:
            was_playing = self._is_playing
            self._stop_tracking()
            self._music.play(start=float(position_seconds))
            self._music.set_volume(self._volume / 100.0)
            self._position = position_seconds
            self._start_time = time.time() - position_seconds
            self._is_playing = True
            self._is_paused = False
            self._start_position_tracking()
            logger.info(f"シーク: {position_seconds}秒")
        except Exception as e:
            logger.error(f"シークエラー: {e}")

    def set_volume(self, volume: int):
        self._volume = max(0, min(100, volume))
        if self._initialized:
            try:
                self._music.set_volume(self._volume / 100.0)
            except Exception:
                pass

    def get_volume(self) -> int:
        return self._volume

    def is_playing(self) -> bool:
        return self._is_playing and not self._is_paused

    def is_paused(self) -> bool:
        return self._is_paused

    def get_position(self) -> int:
        return self._position

    def get_duration(self) -> int:
        return self._duration

    def _stop_tracking(self):
        with self._thread_lock:
            self._current_thread_id += 1
        self._is_playing = False

    def _start_position_tracking(self):
        with self._thread_lock:
            my_id = self._current_thread_id
        t = threading.Thread(
            target=self._position_loop, args=(my_id,), daemon=True
        )
        t.start()

    def _position_loop(self, my_id: int):
        startup_deadline = time.time() + _STARTUP_GRACE
        time.sleep(0.2)

        while True:
            with self._thread_lock:
                if self._current_thread_id != my_id:
                    return

            if not self._is_playing:
                return

            if not self._is_paused:
                elapsed = time.time() - self._start_time
                self._position = int(elapsed)

                if self._duration > 0 and self._position >= self._duration:
                    self._is_playing = False
                    if self._end_callback:
                        self._end_callback()
                    return

                if time.time() > startup_deadline:
                    try:
                        if not self._mixer.music.get_busy() and not self._is_paused:
                            self._is_playing = False
                            if self._end_callback:
                                self._end_callback()
                            return
                    except Exception:
                        pass

                if self._position_callback:
                    progress = (
                        self._position / self._duration if self._duration > 0 else 0.0
                    )
                    self._position_callback(min(progress, 1.0), self._position)

            time.sleep(0.5)

    def cleanup(self):
        self._stop_tracking()
        if self._initialized:
            try:
                self._music.stop()
                self._mixer.quit()
            except Exception:
                pass
