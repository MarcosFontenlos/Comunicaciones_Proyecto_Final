"""Carga de la configuracion local del proyecto.

El archivo real ``config/project.yaml`` no se versiona porque contiene
rutas absolutas de cada maquina. Se versiona ``config/project.example.yaml``
como plantilla.

La ruta del YAML se puede cambiar con la variable de entorno
``PROJECT_CONFIG`` o con ``--config`` en la linea de comandos.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = PROJECT_ROOT / "config"
DEFAULT_CONFIG = CONFIG_DIR / "project.yaml"
EXAMPLE_CONFIG = CONFIG_DIR / "project.example.yaml"


@dataclass(frozen=True)
class Config:
    data_root: Path
    dataroot: Path
    version: str
    results_dir: Path
    work_dir: Path
    can_bus_dir: Path


def _resolve_path(value: str | Path, base: Path) -> Path:
    """Expande variables y rutas relativas al directorio del YAML."""
    path = Path(os.path.expandvars(str(value))).expanduser()
    if not path.is_absolute():
        path = (base / path).resolve()
    return path


def load_config(path: str | Path | None = None) -> Config:
    config_path = Path(
        path or os.environ.get("PROJECT_CONFIG", DEFAULT_CONFIG)
    ).expanduser()

    if not config_path.exists():
        raise FileNotFoundError(
            f"No existe {config_path}.\n"
            f"Copia {EXAMPLE_CONFIG} a {DEFAULT_CONFIG} y ajusta las rutas, "
            "o indica otro archivo con --config."
        )

    try:
        import yaml
    except ImportError as exc:
        raise RuntimeError(
            "Falta PyYAML. Instala con: pip install pyyaml"
        ) from exc

    with config_path.open("r", encoding="utf-8") as fh:
        raw: dict[str, Any] = yaml.safe_load(fh) or {}

    dataset = raw.get("dataset") or {}
    paths = raw.get("paths") or {}
    base = config_path.parent

    version = str(dataset.get("version", "v1.0-mini"))
    data_root_value = paths.get("data_root")
    data_root = (
        _resolve_path(data_root_value, base) if data_root_value else None
    )

    dataroot_value = dataset.get("dataroot")
    if dataroot_value:
        dataroot = _resolve_path(dataroot_value, base)
        if data_root is None:
            data_root = dataroot.parents[1]
    elif data_root is not None:
        dataroot = data_root
    else:
        raise ValueError(
            "Indica paths.data_root o dataset.dataroot en "
            f"{config_path}."
        )

    results_dir = _resolve_path(
        paths.get("results_dir", data_root / "results"), base
    )
    work_dir = _resolve_path(
        paths.get("work_dir", data_root / "work"), base
    )

    can_bus_value = dataset.get("can_bus_dir") or paths.get("can_bus_dir")
    can_bus_dir = (
        _resolve_path(can_bus_value, base)
        if can_bus_value
        else dataroot / "can_bus"
    )

    return Config(
        data_root=data_root,
        dataroot=dataroot,
        version=version,
        results_dir=results_dir,
        work_dir=work_dir,
        can_bus_dir=can_bus_dir,
    )
