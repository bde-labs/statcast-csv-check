"""The installed wheel must contain the column catalog."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _clean_build_debris():
    for name in ("build", "statcast_csv_check.egg-info"):
        path = ROOT / name
        if path.exists():
            shutil.rmtree(path)
    for path in ROOT.rglob("__pycache__"):
        if path.is_dir():
            shutil.rmtree(path, ignore_errors=True)


class InstalledWheelTests(unittest.TestCase):
    def test_wheel_ships_column_catalog_and_imports(self):
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
        sample = ROOT / "samples" / "good-2025.csv"
        try:
            with tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp)
                wheel_dir = work / "wheels"
                site = work / "site"
                wheel_dir.mkdir()
                built = subprocess.run(
                    [
                        sys.executable, "-m", "pip", "wheel",
                        "--no-deps", "--no-build-isolation", "--no-cache-dir",
                        "-w", str(wheel_dir), str(ROOT),
                    ],
                    cwd=work,
                    env=env,
                    text=True,
                    capture_output=True,
                )
                self.assertEqual(built.returncode, 0, built.stderr[-500:])
                wheels = list(wheel_dir.glob("*.whl"))
                self.assertEqual(len(wheels), 1)
                with zipfile.ZipFile(wheels[0]) as archive:
                    names = archive.namelist()
                self.assertIn("statcast_csv_check/columns_119.json", names)
                installed = subprocess.run(
                    [
                        sys.executable, "-m", "pip", "install",
                        "--no-deps", "--no-index", "--no-cache-dir",
                        "--target", str(site), str(wheels[0]),
                    ],
                    cwd=work,
                    env=env,
                    text=True,
                    capture_output=True,
                )
                self.assertEqual(installed.returncode, 0, installed.stderr[-500:])
                run_env = env.copy()
                run_env["PYTHONPATH"] = str(site)
                ran = subprocess.run(
                    [
                        sys.executable, "-B", "-c",
                        "import statcast_csv_check.catalog as catalog\n"
                        "from statcast_csv_check.__main__ import main\n"
                        "assert len(catalog.CATALOG['columns_119']) == 119\n"
                        "raise SystemExit(main([%r]))\n" % str(sample),
                    ],
                    cwd=work,
                    env=run_env,
                    text=True,
                    capture_output=True,
                )
                self.assertEqual(ran.returncode, 0, ran.stderr[-500:] + ran.stdout[-500:])
                self.assertIn("errors=0", ran.stdout)
        finally:
            _clean_build_debris()


if __name__ == "__main__":
    unittest.main()
