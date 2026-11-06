"""Punto de entrada unico del proyecto.

Uso:
    python -m src.cli inventory
    python -m src.cli inventory --config config/project.yaml
    python -m src.cli inventory --dataroot D:\\otra\\ruta\\nuscenes
"""

from __future__ import annotations

import argparse
from pathlib import Path

from .config import load_config
from .inventory import run as run_inventory


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m src.cli")
    sub = parser.add_subparsers(dest="command", required=True)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--config",
        type=Path,
        default=None,
        help="YAML local de configuracion. Por defecto config/project.yaml.",
    )

    inv = sub.add_parser(
        "inventory",
        parents=[common],
        help="Mide bytes y tasas reales por canal del dataset.",
    )
    inv.add_argument(
        "--dataroot",
        type=Path,
        default=None,
        help="Sobrescribe dataset.dataroot del YAML.",
    )
    inv.add_argument(
        "--out",
        type=Path,
        default=None,
        help="CSV de salida. Por defecto <results_dir>/inventory_sample_data.csv.",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    if args.command == "inventory":
        config = load_config(args.config)
        dataroot = args.dataroot or config.dataroot
        out = args.out or config.results_dir / "inventory_sample_data.csv"
        run_inventory(dataroot, config.version, out)


if __name__ == "__main__":
    main()
