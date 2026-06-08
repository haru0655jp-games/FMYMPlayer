import os
import threading
from typing import Callable, Optional
import yt_dlp
from ..models.track import Track
from ..utils.logger import logger
from ..utils.settings import settings


class YouTubeAPI:
    def search(
        self,
        query: str,
        max_results: int = 10,
        on_success: Optional[Callable[[list[Track]], None]] = None,
        on_error: Optional[Callable[[str], None]] = None,
    ):
        def _run():
            try:
                logger.info(f"YouTube検索: {query}")
                ydl_opts = {
                    "quiet": True,
                    "no_warnings": True,
                    "extract_flat": True,
                    "default_search": f"ytsearch{max_results}",
                }
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    result = ydl.extract_info(query, download=False)
                    entries = result.get("entries", []) if result else []
                    tracks = []
                    for entry in entries:
                        if entry:
                            track = Track(
                                id=entry.get("id", ""),
                                title=entry.get("title", ""),
                                artist=entry.get("uploader", ""),
                                duration=entry.get("duration", 0) or 0,
                                youtube_id=entry.get("id", ""),
                                thumbnail_url=entry.get("thumbnail", ""),
                                source="youtube",
                            )
                            tracks.append(track)
                    logger.info(f"YouTube検索結果: {len(tracks)} 件")
                    if on_success:
                        on_success(tracks)
            except Exception as e:
                msg = f"YouTube検索エラー: {e}"
                logger.error(msg)
                if on_error:
                    on_error(msg)

        thread = threading.Thread(target=_run, daemon=True)
        thread.start()

    def download_audio(
        self,
        youtube_id: str,
        on_progress: Optional[Callable[[float, str], None]] = None,
        on_success: Optional[Callable[[str], None]] = None,
        on_error: Optional[Callable[[str], None]] = None,
    ):
        def _run():
            try:
                download_dir = settings.get_download_dir()
                output_template = os.path.join(download_dir, f"{youtube_id}.%(ext)s")

                def progress_hook(d):
                    if d["status"] == "downloading" and on_progress:
                        total = d.get("total_bytes") or d.get("total_bytes_estimate", 1)
                        downloaded = d.get("downloaded_bytes", 0)
                        pct = (downloaded / total * 100) if total else 0
                        speed = d.get("_speed_str", "")
                        on_progress(pct, f"{pct:.1f}% {speed}")
                    elif d["status"] == "finished":
                        logger.info("ダウンロード完了、変換中...")

                ydl_opts = {
                    "format": "bestaudio/best",
                    "outtmpl": output_template,
                    "progress_hooks": [progress_hook],
                    "quiet": True,
                    "no_warnings": True,
                    "postprocessors": [
                        {
                            "key": "FFmpegExtractAudio",
                            "preferredcodec": "mp3",
                            "preferredquality": "192",
                        }
                    ],
                }

                url = f"https://www.youtube.com/watch?v={youtube_id}"
                logger.info(f"音源ダウンロード開始: {youtube_id}")
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([url])

                mp3_path = os.path.join(download_dir, f"{youtube_id}.mp3")
                if os.path.exists(mp3_path):
                    logger.info(f"音源保存: {mp3_path}")
                    if on_success:
                        on_success(mp3_path)
                else:
                    for f in os.listdir(download_dir):
                        if f.startswith(youtube_id):
                            full_path = os.path.join(download_dir, f)
                            if on_success:
                                on_success(full_path)
                            return
                    msg = "ダウンロードファイルが見つかりません"
                    logger.error(msg)
                    if on_error:
                        on_error(msg)
            except Exception as e:
                msg = f"ダウンロードエラー: {e}"
                logger.error(msg)
                if on_error:
                    on_error(msg)

        thread = threading.Thread(target=_run, daemon=True)
        thread.start()

    def get_info(
        self,
        youtube_id: str,
        on_success: Optional[Callable[[Track], None]] = None,
        on_error: Optional[Callable[[str], None]] = None,
    ):
        def _run():
            try:
                url = f"https://www.youtube.com/watch?v={youtube_id}"
                ydl_opts = {"quiet": True, "no_warnings": True}
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(url, download=False)
                    if info and on_success:
                        on_success(Track.from_yt_info(info))
            except Exception as e:
                msg = f"動画情報取得エラー: {e}"
                logger.error(msg)
                if on_error:
                    on_error(msg)

        thread = threading.Thread(target=_run, daemon=True)
        thread.start()
