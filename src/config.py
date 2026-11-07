"""Carga de la configuracion local del proyecto.

``config/project.yaml`` contiene las rutas de cada maquina y no se
versiona. ``config/project.example.yaml`` es la plantilla publica.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = PROJECT_ROOT / "config" / "project.yaml"


@dataclass(frozen=True)
class Config:
    dataroot: Path
    version: str
    results_dir: Path
    work_dir: Path
    can_bus_dir: Path


def _abs(value: str | Path) -> Path:
    """Convierte una ruta relativa en absoluta respecto al proyecto."""
    path = Path(value).expanduser()
    return path if path.is_absolute() else (PROJECT_ROOT / path).resolve()


def load_config() -> Config:
    if not CONFIG_PATH.exists():
        raise FileNotFoundError(
            f"No existe {CONFIG_PATH}. Copia config/project.example.yaml "
            "a config/project.yaml y ajusta las rutas."
        )

    raw: dict[str, Any] = yaml.safe_load(
        CONFIG_PATH.read_text(encoding="utf-8")
    ) or {}
    dataset = raw.get("dataset") or {}
    paths = raw.get("paths") or {}

    if not dataset.get("dataroot"):
        raise ValueError(f"Falta dataset.dataroot en {CONFIG_PATH}")

    dataroot = _abs(dataset["dataroot"])
    data_root = _abs(paths.get("data_root", PROJECT_ROOT))

    return Config(
        dataroot=dataroot,
        version=str(dataset.get("version", "v1.0-mini")),
        results_dir=PROJECT_ROOT / "results",
        work_dir=_abs(paths.get("work_dir", data_root / "work")),
        can_bus_dir=_abs(dataset.get("can_bus_dir", dataroot / "can_bus")),
    )
