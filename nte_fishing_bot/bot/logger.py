from __future__ import annotations

import logging
import time
from collections import defaultdict


class ThrottledLogger:
    def __init__(self, name: str = "nte_fishing_bot", throttle_sec: float = 0.4) -> None:
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.INFO)
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
        self._throttle_sec = throttle_sec
        self._last_log_time: dict[str, float] = defaultdict(float)

    def info(self, message: str, key: str | None = None) -> None:
        self._log(logging.INFO, message, key)

    def warning(self, message: str, key: str | None = None) -> None:
        self._log(logging.WARNING, message, key)

    def error(self, message: str, key: str | None = None) -> None:
        self._log(logging.ERROR, message, key)

    def _log(self, level: int, message: str, key: str | None) -> None:
        if key is None:
            self.logger.log(level, message)
            return
        now = time.time()
        if now - self._last_log_time[key] >= self._throttle_sec:
            self._last_log_time[key] = now
            self.logger.log(level, message)
