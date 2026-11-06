"""Pruebas del inventario con un dataset nuScenes sintetico."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from src.inventory import inventory


def write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


class InventoryTest(unittest.TestCase):
    def test_rates_and_points(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            meta = root / "v1.0-mini"
            (root / "samples" / "CAM_FRONT").mkdir(parents=True)
            (root / "sweeps" / "LIDAR_TOP").mkdir(parents=True)
            (root / "sweeps" / "RADAR_FRONT").mkdir(parents=True)

            # Dos muestras por canal, separadas 1 s.
            camera = root / "samples" / "CAM_FRONT" / "cam.jpg"
            camera.write_bytes(b"x" * 100)
            lidar = root / "sweeps" / "LIDAR_TOP" / "lidar.bin"
            lidar.write_bytes(b"x" * 200)  # 10 puntos * 20 B
            radar = root / "sweeps" / "RADAR_FRONT" / "radar.pcd"
            header = (
                b"# .PCD v0.7\nVERSION 0.7\nFIELDS x y z\nSIZE 4 4 4\n"
                b"TYPE F F F\nCOUNT 1 1 1\nWIDTH 2\nHEIGHT 1\n"
                b"VIEWPOINT 0 0 0 1 0 0 0\nPOINTS 2\nDATA binary\n"
            )
            radar.write_bytes(header + b"x" * 86)  # 2 puntos * 43 B

            write_json(meta / "sensor.json", [
                {"token": "s-cam", "channel": "CAM_FRONT"},
                {"token": "s-lidar", "channel": "LIDAR_TOP"},
                {"token": "s-radar", "channel": "RADAR_FRONT"},
            ])
            write_json(meta / "calibrated_sensor.json", [
                {"token": "c-cam", "sensor_token": "s-cam"},
                {"token": "c-lidar", "sensor_token": "s-lidar"},
                {"token": "c-radar", "sensor_token": "s-radar"},
            ])
            write_json(meta / "sample.json", [
                {"token": "sample-1", "scene_token": "scene-1"},
            ])
            write_json(meta / "sample_data.json", [
                {
                    "token": "sd-cam-1",
                    "sample_token": "sample-1",
                    "calibrated_sensor_token": "c-cam",
                    "filename": "samples/CAM_FRONT/cam.jpg",
                    "timestamp": 1_000_000,
                    "width": 1600,
                    "height": 900,
                },
                {
                    "token": "sd-cam-2",
                    "sample_token": "sample-1",
                    "calibrated_sensor_token": "c-cam",
                    "filename": "samples/CAM_FRONT/cam.jpg",
                    "timestamp": 2_000_000,
                    "width": 1600,
                    "height": 900,
                },
                {
                    "token": "sd-lidar-1",
                    "sample_token": "sample-1",
                    "calibrated_sensor_token": "c-lidar",
                    "filename": "sweeps/LIDAR_TOP/lidar.bin",
                    "timestamp": 1_000_000,
                },
                {
                    "token": "sd-lidar-2",
                    "sample_token": "sample-1",
                    "calibrated_sensor_token": "c-lidar",
                    "filename": "sweeps/LIDAR_TOP/lidar.bin",
                    "timestamp": 2_000_000,
                },
                {
                    "token": "sd-radar-1",
                    "sample_token": "sample-1",
                    "calibrated_sensor_token": "c-radar",
                    "filename": "sweeps/RADAR_FRONT/radar.pcd",
                    "timestamp": 1_000_000,
                },
                {
                    "token": "sd-radar-2",
                    "sample_token": "sample-1",
                    "calibrated_sensor_token": "c-radar",
                    "filename": "sweeps/RADAR_FRONT/radar.pcd",
                    "timestamp": 2_000_000,
                },
            ])

            rows = {row["channel"]: row for row in inventory(root)}

            self.assertEqual(len(rows), 3)
            self.assertEqual(rows["CAM_FRONT"]["samples"], 2)
            self.assertEqual(rows["CAM_FRONT"]["mean_bytes_per_sample"], 100.0)
            self.assertEqual(rows["LIDAR_TOP"]["mean_points_per_sample"], 10.0)
            self.assertEqual(rows["RADAR_FRONT"]["mean_points_per_sample"], 2.0)
            self.assertAlmostEqual(
                rows["CAM_FRONT"]["raw_Mbps"], 69.12, places=3
            )
            self.assertAlmostEqual(
                rows["LIDAR_TOP"]["stored_Mbps"], 0.0032, places=6
            )


if __name__ == "__main__":
    unittest.main()
