"""Regression checks for the initial, behavior-preserving module extraction.

Baseline hashes were produced from main ae649084cd314285fd6bb5e67361cdf8de6ccc00
on synthetic inputs. No tools or cluster commands execute.
"""
import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
import pandas as pd
import yaml
from PyQt5.QtWidgets import QApplication

from fermiphased.generation import ScriptGenerator
from fermiphased.gui import FermiScriptGenerator
from tests.fixtures import ADAPTIVE, BASIC, CONFIG, JOINT, files, inputs, snapshot

BASELINE = json.loads(Path(__file__).with_name("baseline_hashes.json").read_text())
ROOT = Path(__file__).resolve().parents[1]


class GenerationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def run_mode(self, mode, *, gui=False, upload=False):
        statuses, transfers = [], []
        old_cwd = Path.cwd()
        with tempfile.TemporaryDirectory() as directory:
            try:
                os.chdir(directory)
                files()
                if gui:
                    window = FermiScriptGenerator(CONFIG)
                    window.mode_switch.setCurrentText(mode)
                    for key, value in inputs(mode).items():
                        if key in window.fields:
                            window.fields[key].setText(value)
                    window.upload_toggle.setChecked(False)
                    window.generate_scripts()
                    statuses = window.status_text.toPlainText().splitlines()
                    window.close()
                    window.deleteLater()
                    self.app.processEvents()
                else:
                    generator = ScriptGenerator(
                        inputs(mode), CONFIG, status=statuses.append,
                        upload=upload, transfer=lambda *args: transfers.append(args)
                    )
                    generator.generate_scripts()
                contents = snapshot()
                # The generated driver is a separate file with its own main guard.
                if "analyze_phases.py" in contents:
                    ast.parse(contents["analyze_phases.py"].decode())
                return contents, statuses, transfers
            finally:
                os.chdir(old_cwd)

    def assert_matches_baseline(self, mode, contents):
        # Hash the full original shell/Python/YAML bytes; the adaptive CSV uses
        # floating-point formatting which can differ across pandas versions.
        self.assertEqual(set(contents), set(BASELINE[mode]["sha256"]))
        for filename, digest in BASELINE[mode]["sha256"].items():
            if filename != "adaptive_bins.csv":
                self.assertEqual(hashlib.sha256(contents[filename]).hexdigest(), digest, filename)

    def test_basic_generation_matches_baseline(self):
        contents, status, transfers = self.run_mode(BASIC)
        self.assert_matches_baseline(BASIC, contents)
        cfg = yaml.safe_load(contents["config.yaml"])
        self.assertEqual(cfg["selection"]["emin"], 300)
        self.assertEqual(cfg["selection"]["evclass"], 128)
        self.assertEqual(cfg["data"]["ltcube"], "./ltcube_00.fits")
        self.assertFalse(transfers)
        self.assertFalse(any("error" in line.lower() for line in status))

    def test_joint_two_epoch_generation_matches_baseline(self):
        contents, status, _ = self.run_mode(JOINT)
        self.assert_matches_baseline(JOINT, contents)
        self.assertIn("Scripts successfully saved", status[-1])

    def test_adaptive_existing_failure_is_not_hidden(self):
        import io
        contents, status, transfers = self.run_mode(ADAPTIVE)
        self.assert_matches_baseline(ADAPTIVE, contents)
        data = pd.read_csv(io.BytesIO(contents["adaptive_bins.csv"]))
        phases = np.linspace(.03, .97, 11)[1:-1]
        np.testing.assert_allclose(data["Bin Start"], phases[::3])
        np.testing.assert_allclose(data["Bin End"], [phases[3], phases[6], 1.0])
        self.assertTrue(any("Adaptive binning error" in line and "phase_bins" in line for line in status))
        self.assertFalse(transfers)

    def test_gui_delegates_all_modes(self):
        for mode in (BASIC, ADAPTIVE, JOINT):
            with self.subTest(mode=mode):
                headless, status, _ = self.run_mode(mode)
                gui, gui_status, _ = self.run_mode(mode, gui=True)
                self.assertEqual(gui, headless)
                self.assertEqual(gui_status, status)

    def test_transfer_only_when_requested_uses_passed_config(self):
        _, _, off = self.run_mode(BASIC)
        _, _, on = self.run_mode(BASIC, upload=True)
        self.assertEqual(off, [])
        self.assertEqual(on, [("output", "/remote/run", CONFIG)])

    def test_import_does_not_prompt_or_create_configuration(self):
        env = {**os.environ, "PYTHONPATH": str(ROOT) + os.pathsep + os.environ.get("PYTHONPATH", "")}
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(
                [sys.executable, "-c", "import FermiPhased; import fermiphased.generation"],
                cwd=directory, env=env, stdin=subprocess.DEVNULL,
                capture_output=True, text=True, timeout=15,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(Path(directory, "setup.yaml").exists())


if __name__ == "__main__":
    unittest.main()
