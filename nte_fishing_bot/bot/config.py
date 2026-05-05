from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass
class ROI:
    x: int
    y: int
    w: int
    h: int


class Config:
    def __init__(self, data: dict[str, Any], root_dir: Path) -> None:
        self.data = data
        self.root_dir = root_dir

    @classmethod
    def load(cls, config_path: str | Path) -> "Config":
        path = Path(config_path)
        with path.open("r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        return cls(data=data, root_dir=path.parent)

    def get(self, key_path: str, default: Any = None) -> Any:
        node: Any = self.data
        for key in key_path.split("."):
            if not isinstance(node, dict) or key not in node:
                return default
            node = node[key]
        return node

    def get_roi(self, name: str) -> ROI:
        roi_data = self.get(f"roi.{name}")
        if not roi_data:
            raise ValueError(f"ROI '{name}' not found in config")
        return ROI(
            x=int(roi_data["x"]),
            y=int(roi_data["y"]),
            w=int(roi_data["w"]),
            h=int(roi_data["h"]),
        )

    def template_path(self, filename: str) -> Path:
        return self.root_dir / "templates" / filename
