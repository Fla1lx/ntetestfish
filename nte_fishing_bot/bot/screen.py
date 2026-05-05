from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import mss
import numpy as np

from .config import ROI


class ScreenCapture:
    def __init__(self) -> None:
        self.sct = mss.mss()
        self.monitor = self.sct.monitors[1]

    def capture(self, roi: ROI | None = None) -> np.ndarray:
        region: dict[str, Any]
        if roi is None:
            region = self.monitor
        else:
            region = {
                "left": roi.x,
                "top": roi.y,
                "width": roi.w,
                "height": roi.h,
            }
        raw = self.sct.grab(region)
        frame = np.array(raw)
        return cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)

    @staticmethod
    def save_debug_image(image: np.ndarray, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(path), image)
