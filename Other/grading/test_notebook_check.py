"""Regression checks for extracting solutions from notebooks."""
import json
import tempfile
import unittest
from pathlib import Path

from notebook_check import solution_namespace


class NotebookExtractionTest(unittest.TestCase):
    def test_experiment_in_helper_cell_is_not_executed(self):
        notebook = {'cells': [
            {'cell_type': 'code', 'source': ['def solution(value):\n', '    return helper(value)\n']},
            {'cell_type': 'code', 'source': [
                'result = selected_method(data)\n',
                'offset = 2\n',
                'def helper(value):\n',
                '    return value + offset\n',
            ]},
        ]}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'homework.ipynb'
            path.write_text(json.dumps(notebook))
            namespace = solution_namespace(path)
        self.assertEqual(namespace['solution'](3), 5)


if __name__ == '__main__':
    unittest.main()
