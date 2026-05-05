from __future__ import annotations

import enum
import time

from .config import Config
from .input_controller import InputController
from .logger import ThrottledLogger
from .screen import ScreenCapture
from .vision import Vision


class BotState(enum.Enum):
    IDLE = "IDLE"
    WAIT_CAST = "WAIT_CAST"
    WAIT_BITE = "WAIT_BITE"
    REELING = "REELING"
    CAUGHT = "CAUGHT"
    PAUSED = "PAUSED"


class FishingStateMachine:
    def __init__(
        self,
        config: Config,
        screen: ScreenCapture,
        vision: Vision,
        input_controller: InputController,
        logger: ThrottledLogger,
    ) -> None:
        self.config = config
        self.screen = screen
        self.vision = vision
        self.input = input_controller
        self.logger = logger
        self.state = BotState.WAIT_CAST
        self.last_action_ts = 0.0
        self.last_reeling_seen_ts = 0.0

    def set_paused(self, paused: bool) -> None:
        self.state = BotState.PAUSED if paused else BotState.WAIT_CAST
        self.input.release_all()
        self.logger.info(f"Bot state -> {self.state.value}")

    def can_act(self) -> bool:
        cooldown = self.config.get("loop.action_cooldown", 0.35)
        return time.time() - self.last_action_ts >= cooldown

    def mark_action(self) -> None:
        self.last_action_ts = time.time()

    def step(self) -> None:
        if self.state == BotState.PAUSED:
            return

        if self.state == BotState.WAIT_CAST:
            frame = self.screen.capture(self.config.get_roi("f_prompt"))
            if self.vision.detect_f_prompt(frame) and self.can_act():
                self.input.press_f()
                self.mark_action()
                self.state = BotState.WAIT_BITE
                self.logger.info("Transition: WAIT_CAST -> WAIT_BITE")
            return

        if self.state == BotState.WAIT_BITE:
            bite_frame = self.screen.capture(self.config.get_roi("bite_prompt"))
            f_frame = self.screen.capture(self.config.get_roi("f_prompt"))
            bite = self.vision.detect_bite_prompt(bite_frame)
            f_ok = self.vision.detect_f_prompt(f_frame)
            if (bite or f_ok) and self.can_act():
                self.input.press_f()
                self.mark_action()
                self.state = BotState.REELING
                self.last_reeling_seen_ts = time.time()
                self.logger.info("Transition: WAIT_BITE -> REELING")
            return

        if self.state == BotState.REELING:
            caught_frame = self.screen.capture(self.config.get_roi("caught_screen"))
            if self.vision.detect_caught_screen(caught_frame) and self.can_act():
                self.input.release_all()
                self.input.press_space()
                self.mark_action()
                self.state = BotState.WAIT_CAST
                self.logger.info("Transition: REELING -> WAIT_CAST (caught)")
                return

            bar_frame = self.screen.capture(self.config.get_roi("tension_bar"))
            bar = self.vision.detect_tension_bar(bar_frame)
            if bar.found:
                self.last_reeling_seen_ts = time.time()
                deadzone = self.config.get("control.deadzone_px", 12)
                max_error = self.config.get("control.max_error_to_hold", 240)

                if abs(bar.error) <= deadzone:
                    self.input.release_all()
                elif bar.error > deadzone and abs(bar.error) <= max_error:
                    self.input.hold_a()
                elif bar.error < -deadzone and abs(bar.error) <= max_error:
                    self.input.hold_d()
                else:
                    self.input.release_all()
            else:
                if time.time() - self.last_reeling_seen_ts > self.config.get("loop.stuck_release_timeout", 1.2):
                    self.input.release_all()
            return

        if self.state == BotState.CAUGHT and self.can_act():
            self.input.release_all()
            self.input.press_space()
            self.mark_action()
            self.state = BotState.WAIT_CAST
