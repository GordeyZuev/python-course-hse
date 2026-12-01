"""Big HW P2: values, isolated functions and matching notebook checks."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
HW = ROOT / 'Materials/Pro/Homeworks/BIH_HW/HW_2'


class BigHW2Tests(unittest.TestCase):
    def run_answer(self, source, task):
        with tempfile.NamedTemporaryFile(suffix='.ipynb', mode='w') as f:
            json.dump({'cells':[{'cell_type':'code','source':source}]}, f); f.flush()
            return subprocess.run([sys.executable, str(ROOT/'Other/grading/notebook_check.py'),
                                   f.name, task], cwd=HW, env={**__import__('os').environ,'PYTHONPATH':str(HW)},
                                  capture_output=True, timeout=60)

    def test_partial_work_does_not_need_other_tasks(self):
        good = 'import pandas as pd\ndef parse_band(bands):\n    return bands.str.extract(r"^(?P<prefix>[A-Z]{4}) (?P<number>[0-9]+) (?P<sex>[FM])\\Z")\n'
        self.assertEqual(self.run_answer(good, 'parse_band').returncode, 0)
        self.assertNotEqual(self.run_answer('def parse_band(bands): return None', 'parse_band').returncode, 0)

    def test_calculated_value(self):
        good='import pandas as pd\ngps_positions=pd.read_csv("data/fixes.csv.gz")\nfirst_position=gps_positions[["band","device","x","y"]].head(1)'
        self.assertEqual(self.run_answer(good, 'first_position').returncode, 0)
        self.assertNotEqual(self.run_answer('first_position = ...', 'first_position').returncode, 0)

    def test_score_contract(self):
        tasks=json.loads((HW/'homework.json').read_text())['tasks']
        self.assertAlmostEqual(sum(t['points'] for t in tasks if t['mode']=='auto'),8.8)
        self.assertAlmostEqual(sum(t['points'] for t in tasks if t['mode']=='manual' and not t['bonus']),1.2)
        self.assertAlmostEqual(sum(t['points'] for t in tasks),10.1)

if __name__=='__main__':unittest.main()
