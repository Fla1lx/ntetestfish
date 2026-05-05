from __future__ import annotations

import time
from pathlib import Path

import keyboard

from bot.config import Config
from bot.input_controller import InputController
from bot.logger import ThrottledLogger
from bot.screen import ScreenCapture
from bot.state_machine import FishingStateMachine
from bot.vision import Vision


def main() -> None:
    project_root = Path(__file__).resolve().parent
    config = Config.load(project_root / "config.yaml")
    logger = ThrottledLogger(throttle_sec=config.get("logging.throttle_sec", 0.35))
    screen = ScreenCapture()
    input_controller = InputController(
        key_press_duration=config.get("loop.key_press_duration", 0.06),
        pre_f_delay=(
            config.get("loop.pre_f_delay_min", 0.05),
            config.get("loop.pre_f_delay_max", 0.15),
        ),
    )
    vision = Vision(config=config, logger=logger)
    fsm = FishingStateMachine(config, screen, vision, input_controller, logger)

    running = True
    paused = True

    def toggle_pause() -> None:
        nonlocal paused
        paused = not paused
        fsm.set_paused(paused)
        logger.info(f"Paused={paused}")

    def stop_bot() -> None:
        nonlocal running
        running = False
        logger.info("Stopping bot by F9")

    def save_screenshot() -> None:
        frame = screen.capture(None)
        ts = int(time.time() * 1000)
        path = config.root_dir / "debug" / f"manual_{ts}.png"
        screen.save_debug_image(frame, path)
        logger.info(f"Saved screenshot: {path}")

    keyboard.add_hotkey("F8", toggle_pause)
    keyboard.add_hotkey("F9", stop_bot)
    keyboard.add_hotkey("F10", save_screenshot)

    logger.info("Bot ready. F8 start/pause, F9 stop, F10 screenshot.")

    try:
        while running:
            if not paused:
                fsm.step()
            time.sleep(config.get("loop.loop_delay", 0.03))
    finally:
        input_controller.release_all()
        logger.info("Released all keys. Bye.")


if __name__ == "__main__":
    main()
