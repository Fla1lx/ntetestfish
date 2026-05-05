from __future__ import annotations

import random
import time

import pydirectinput


class InputController:
    def __init__(self, key_press_duration: float = 0.06, pre_f_delay: tuple[float, float] = (0.05, 0.15)) -> None:
        self.key_press_duration = key_press_duration
        self.pre_f_delay = pre_f_delay
        self._holding_a = False
        self._holding_d = False

    def tap_key(self, key: str, duration: float | None = None) -> None:
        dur = self.key_press_duration if duration is None else duration
        pydirectinput.keyDown(key)
        time.sleep(dur)
        pydirectinput.keyUp(key)

    def press_f(self) -> None:
        time.sleep(random.uniform(*self.pre_f_delay))
        self.tap_key("f")

    def press_space(self) -> None:
        self.tap_key("space")

    def hold_a(self) -> None:
        if self._holding_d:
            self.release_d()
        if not self._holding_a:
            pydirectinput.keyDown("a")
            self._holding_a = True

    def hold_d(self) -> None:
        if self._holding_a:
            self.release_a()
        if not self._holding_d:
            pydirectinput.keyDown("d")
            self._holding_d = True

    def release_a(self) -> None:
        if self._holding_a:
            pydirectinput.keyUp("a")
            self._holding_a = False

    def release_d(self) -> None:
        if self._holding_d:
            pydirectinput.keyUp("d")
            self._holding_d = False

    def release_all(self) -> None:
        self.release_a()
        self.release_d()
