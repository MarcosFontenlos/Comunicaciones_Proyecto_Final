"""Inventario de tasas reales de nuScenes.

Lee directamente las tablas JSON de ``v1.0-mini`` para no depender de
``nuscenes-devkit``. Para cada canal y escena calcula:

- numero de muestras y bytes almacenados,
- duracion real entre la primera y la ultima muestra,
- tasa medida en MB/s y Mbps,
- tasa "cruda" de referencia (RGB sin comprimir para camaras),
- bytes y puntos medios por muestra.

El resultado se escribe en un CSV y se imprime como tabla Markdown.
"""

from __future__ import annotations

import csv
import json
import statistics
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

CAMERA_BYTES_PER_PIXEL = 3
LIDAR_BYTES_PER_POINT = 20
RADAR_BYTES_PER_POINT = 43


def load_table(
    dataroot: Path, name: str, version: str = "v1.0-mini"
) -> list[dict[str, Any]]:
    path = dataroot / version / f"{name}.json"
    if not path.exists():
        raise FileNotFoundError(
            f"No existe {path}. Comprueba que v1.0-mini esta descomprimido "
            f"en {dataroot}."
        )
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def modality(channel: str) -> str:
    if channel.startswith("CAM"):
        return "camera"
    if channel.startswith("LIDAR"):
        return "lidar"
    if channel.startswith("RADAR"):
        return "radar"
    return "other"


def pcd_payload_bytes(path: Path) -> int:
    """Bytes de datos de un PCD binario, descontando la cabecera ASCII."""
    header_len = 0
    with path.open("rb") as fh:
        for line in fh:
            header_len += len(line)
            if line.startswith(b"DATA"):
                break
    return max(path.stat().st_size - header_len, 0)


def raw_bytes_for_sample(channel: str, sd: dict[str, Any], path: Path) -> int:
    """Bytes de una muestra sin la compresion propia del formato.

    Las camaras se guardan en JPEG; para comparar con H.264 usamos RGB24.
    El LiDAR ya es un binario float32 sin comprimir y el radar son
    detecciones procesadas, asi que en ambos casos el tamano del fichero
    es la referencia disponible.
    """
    if modality(channel) == "camera":
        width = int(sd.get("width") or 1600)
        height = int(sd.get("height") or 900)
        return width * height * CAMERA_BYTES_PER_PIXEL
    return path.stat().st_size


def points_for_sample(channel: str, path: Path) -> float:
    """Puntos por muestra para LiDAR y radar; 0 para camaras."""
    mod = modality(channel)
    if mod == "lidar":
        return path.stat().st_size / LIDAR_BYTES_PER_POINT
    if mod == "radar":
        return pcd_payload_bytes(path) / RADAR_BYTES_PER_POINT
    return 0.0


@dataclass
class SceneChannel:
    channel: str
    modality: str
    n: int = 0
    stored_bytes: int = 0
    raw_bytes: int = 0
    points: float = 0.0
    timestamps: list[int] = field(default_factory=list)


def inventory(
    dataroot: Path, version: str = "v1.0-mini"
) -> list[dict[str, Any]]:
    sample_data = load_table(dataroot, "sample_data", version)
    samples = {
        r["token"]: r for r in load_table(dataroot, "sample", version)
    }
    calibrated = {
        r["token"]: r
        for r in load_table(dataroot, "calibrated_sensor", version)
    }
    sensors = {
        r["token"]: r for r in load_table(dataroot, "sensor", version)
    }

    groups: dict[tuple[str, str], SceneChannel] = {}
    missing = 0

    for sd in sample_data:
        sample = samples.get(sd.get("sample_token", ""))
        if sample is None:
            continue
        cal = calibrated[sd["calibrated_sensor_token"]]
        channel = sensors[cal["sensor_token"]]["channel"]
        key = (sample["scene_token"], channel)
        group = groups.get(key)
        if group is None:
            group = groups[key] = SceneChannel(
                channel=channel, modality=modality(channel)
            )

        path = dataroot / sd["filename"]
        if not path.exists():
            missing += 1
            continue

        group.n += 1
        group.stored_bytes += path.stat().st_size
        group.raw_bytes += raw_bytes_for_sample(channel, sd, path)
        group.points += points_for_sample(channel, path)
        group.timestamps.append(int(sd["timestamp"]))

    if missing:
        print(f"AVISO: {missing} ficheros de sample_data no encontrados.")

    # Agrega por canal: suma duraciones por escena para no incluir los
    # huecos temporales entre escenas.
    per_channel: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "n": 0,
            "stored_bytes": 0,
            "raw_bytes": 0,
            "points": 0.0,
            "duration_s": 0.0,
            "scene_rates_mbps": [],
        }
    )

    for group in groups.values():
        if group.n < 2:
            continue
        duration = (max(group.timestamps) - min(group.timestamps)) / 1e6
        if duration <= 0:
            continue

        agg = per_channel[group.channel]
        agg["modality"] = group.modality
        agg["n"] += group.n
        agg["stored_bytes"] += group.stored_bytes
        agg["raw_bytes"] += group.raw_bytes
        agg["points"] += group.points
        agg["duration_s"] += duration
        agg["scene_rates_mbps"].append(
            group.stored_bytes * 8 / duration / 1e6
        )

    rows: list[dict[str, Any]] = []
    for channel, agg in per_channel.items():
        duration = agg["duration_s"]
        n = agg["n"]
        stored_mbps = agg["stored_bytes"] * 8 / duration / 1e6
        raw_mbps = agg["raw_bytes"] * 8 / duration / 1e6
        scene_rates = agg["scene_rates_mbps"]

        rows.append(
            {
                "channel": channel,
                "modality": agg["modality"],
                "samples": n,
                "duration_s": round(duration, 3),
                "stored_bytes": agg["stored_bytes"],
                "stored_MBps": round(agg["stored_bytes"] / duration / 1e6, 6),
                "stored_Mbps": round(stored_mbps, 6),
                "mean_bytes_per_sample": round(agg["stored_bytes"] / n, 2),
                "mean_points_per_sample": round(agg["points"] / n, 2),
                "raw_MBps": round(agg["raw_bytes"] / duration / 1e6, 6),
                "raw_Mbps": round(raw_mbps, 6),
                "factor_raw_over_stored": round(raw_mbps / stored_mbps, 3)
                if stored_mbps
                else "",
                "scene_mean_Mbps": round(statistics.mean(scene_rates), 6),
                "scene_std_Mbps": round(statistics.pstdev(scene_rates), 6)
                if len(scene_rates) > 1
                else 0.0,
            }
        )

    order = {"camera": 0, "lidar": 1, "radar": 2, "other": 3}
    rows.sort(key=lambda r: (order.get(r["modality"], 9), r["channel"]))
    return rows


def write_csv(rows: list[dict[str, Any]], path: Path) -> None:
    if not rows:
        raise SystemExit("No se ha generado ninguna fila; revisa el dataset.")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def print_markdown(rows: list[dict[str, Any]]) -> None:
    headers = [
        "Canal",
        "Tipo",
        "Muestras",
        "MB/s",
        "Mbps",
        "B/muestra",
        "Pts/muestra",
        "MB/s crudo",
        "Mbps crudo",
        "Factor",
    ]
    print("| " + " | ".join(headers) + " |")
    print("|" + "|".join(["---"] * len(headers)) + "|")
    for r in rows:
        print(
            "| {channel} | {modality} | {samples} | {stored_MBps:.3f} | "
            "{stored_Mbps:.3f} | {mean_bytes_per_sample:.1f} | "
            "{mean_points_per_sample:.1f} | {raw_MBps:.3f} | "
            "{raw_Mbps:.3f} | {factor_raw_over_stored} |".format(**r)
        )

    total_stored = sum(r["stored_Mbps"] for r in rows)
    total_raw = sum(r["raw_Mbps"] for r in rows)
    print(
        f"\nSuma de canales: {total_stored:.1f} Mbps almacenados "
        f"({total_stored / 8:.1f} MB/s); {total_raw:.1f} Mbps crudos "
        f"({total_raw / 8:.1f} MB/s)."
    )
    print(
        "Nota: LiDAR y radar se toman como crudos porque sus ficheros ya "
        "son binarios sin comprimir / detecciones procesadas."
    )


def run(dataroot: Path, version: str, out: Path) -> list[dict[str, Any]]:
    rows = inventory(dataroot, version)
    write_csv(rows, out)
    print_markdown(rows)
    print(f"\nCSV: {out}")
    return rows
