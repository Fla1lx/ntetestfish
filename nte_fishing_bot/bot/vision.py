from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from .config import Config
from .logger import ThrottledLogger


@dataclass
class TensionBarInfo:
    found: bool
    green_min_x: int = 0
    green_max_x: int = 0
    green_center_x: int = 0
    yellow_x: int = 0
    error: int = 0


class Vision:
    def __init__(self, config: Config, logger: ThrottledLogger) -> None:
        self.config = config
        self.logger = logger

    def find_template(self, screen: np.ndarray, template_path: Path, threshold: float) -> tuple[bool, float, tuple[int, int]]:
        if not template_path.exists():
            self.logger.warning(f"Template missing: {template_path}")
            return False, 0.0, (0, 0)
        template = cv2.imread(str(template_path), cv2.IMREAD_COLOR)
        if template is None:
            self.logger.warning(f"Cannot read template: {template_path}")
            return False, 0.0, (0, 0)

        result = cv2.matchTemplate(screen, template, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(result)
        return max_val >= threshold, float(max_val), (int(max_loc[0]), int(max_loc[1]))

    def detect_f_prompt(self, screen: np.ndarray) -> bool:
        ok, score, _ = self.find_template(screen, self.config.template_path("f_prompt.png"), self.config.get("thresholds.f_prompt", 0.8))
        self.logger.info(f"f_prompt={ok}, score={score:.3f}", key="f_prompt")
        return ok

    def detect_bite_prompt(self, screen: np.ndarray) -> bool:
        ok, score, _ = self.find_template(screen, self.config.template_path("fish_bite.png"), self.config.get("thresholds.bite_prompt", 0.8))
        self.logger.info(f"bite_prompt={ok}, score={score:.3f}", key="bite")
        return ok

    def detect_caught_screen(self, screen: np.ndarray) -> bool:
        ok, score, _ = self.find_template(screen, self.config.template_path("caught_screen.png"), self.config.get("thresholds.caught_screen", 0.8))
        self.logger.info(f"caught_screen={ok}, score={score:.3f}", key="caught")
        return ok

    def detect_tension_bar(self, screen: np.ndarray) -> TensionBarInfo:
        hsv = cv2.cvtColor(screen, cv2.COLOR_BGR2HSV)
        green_low = np.array(self.config.get("hsv.green.lower", [35, 60, 60]), dtype=np.uint8)
        green_high = np.array(self.config.get("hsv.green.upper", [90, 255, 255]), dtype=np.uint8)
        yellow_low = np.array(self.config.get("hsv.yellow.lower", [18, 120, 120]), dtype=np.uint8)
        yellow_high = np.array(self.config.get("hsv.yellow.upper", [40, 255, 255]), dtype=np.uint8)

        green_mask = cv2.inRange(hsv, green_low, green_high)
        yellow_mask = cv2.inRange(hsv, yellow_low, yellow_high)

        green_contours, _ = cv2.findContours(green_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        yellow_contours, _ = cv2.findContours(yellow_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        if not green_contours or not yellow_contours:
            return TensionBarInfo(found=False)

        green = max(green_contours, key=cv2.contourArea)
        yellow = max(yellow_contours, key=cv2.contourArea)

        gx, _, gw, _ = cv2.boundingRect(green)
        yx, _, yw, _ = cv2.boundingRect(yellow)
        green_min_x = gx
        green_max_x = gx + gw
        green_center_x = gx + gw // 2
        yellow_x = yx + yw // 2
        error = yellow_x - green_center_x

        info = TensionBarInfo(
            found=True,
            green_min_x=green_min_x,
            green_max_x=green_max_x,
            green_center_x=green_center_x,
            yellow_x=yellow_x,
            error=error,
        )

        if self.config.get("debug", False):
            debug = screen.copy()
            cv2.rectangle(debug, (gx, 0), (gx + gw, debug.shape[0] - 1), (0, 255, 0), 2)
            cv2.rectangle(debug, (yx, 0), (yx + yw, debug.shape[0] - 1), (0, 255, 255), 2)
            cv2.putText(debug, f"err={error}", (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)
            ts = int(time.time() * 1000)
            out = self.config.root_dir / "debug" / f"tension_{ts}.png"
            cv2.imwrite(str(out), debug)

        self.logger.info(
            f"bar: green=({green_min_x},{green_max_x}) center={green_center_x}; yellow={yellow_x}; err={error}",
            key="bar",
        )
        return info
