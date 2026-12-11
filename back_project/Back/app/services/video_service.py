from __future__ import annotations

import threading
import time
from datetime import datetime, timezone
from typing import Any

from app.core.config import settings

try:
    import cv2
except Exception:  # pragma: no cover
    cv2 = None


class VideoService:
    def __init__(self, source: str | None = None):
        self.source = source if source is not None else settings.video_source
        if isinstance(self.source, str) and self.source.isdigit():
            self.source = int(self.source)
        self._capture = None
        self._thread: threading.Thread | None = None
        self._running = False
        self._lock = threading.Lock()
        self._last_frame = None
        self._last_frame_ts: str | None = None

    def start(self):
        if self._running or cv2 is None or self.source is None:
            return
        self._capture = cv2.VideoCapture(self.source)
        if not self._capture or not self._capture.isOpened():
            self._capture = None
            return
        self._running = True
        self._thread = threading.Thread(target=self._read_loop, daemon=True)
        self._thread.start()

    def _read_loop(self):
        while self._running:
            if not self._capture:
                time.sleep(0.2)
                continue
            ok, frame = self._capture.read()
            if ok and frame is not None:
                with self._lock:
                    self._last_frame = frame.copy()
                    self._last_frame_ts = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            else:
                time.sleep(0.2)

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=1)
        if self._capture:
            self._capture.release()
        self._thread = None
        self._capture = None

    def status(self) -> dict[str, Any]:
        with self._lock:
            has_frame = self._last_frame is not None
            return {
                "available": bool(self._capture is not None and has_frame),
                "opened": bool(self._capture is not None),
                "source": str(self.source) if self.source is not None else None,
                "last_frame_ts": self._last_frame_ts,
            }

    def get_jpeg(self) -> bytes | None:
        if cv2 is None:
            return None
        with self._lock:
            frame = None if self._last_frame is None else self._last_frame.copy()
        if frame is None:
            return None
        ok, buffer = cv2.imencode(".jpg", frame)
        return buffer.tobytes() if ok else None


video_service = VideoService()
