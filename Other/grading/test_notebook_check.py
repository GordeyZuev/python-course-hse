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

    def test_setup_imports_survive_line_magic(self):
        notebook = {'cells': [
            {'cell_type': 'code', 'source': ['%matplotlib inline\n', 'import copy\n']},
            {'cell_type': 'code', 'source': ['def solution(value):\n',
                                             '    return copy.deepcopy(value)\n']},
        ]}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'homework.ipynb'
            path.write_text(json.dumps(notebook))
            namespace = solution_namespace(path)
        original = [1]
        result = namespace['solution'](original)
        self.assertEqual(result, original)
        self.assertIsNot(result, original)

    def test_project_import_does_not_affect_auto_solutions(self):
        notebook = {'cells': [
            {'cell_type': 'code', 'source': ['def solution(value):\n',
                                             '    return value + 1\n']},
            {'cell_type': 'markdown', 'id': 'task-11', 'source': ['№12']},
            {'cell_type': 'code', 'source': ['from unavailable_project_package import filter\n',
                                             'def restore_image(value):\n',
                                             '    return filter(value)\n']},
        ]}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'homework.ipynb'
            path.write_text(json.dumps(notebook))
            namespace = solution_namespace(path)
        self.assertEqual(namespace['solution'](2), 3)
        self.assertNotIn('restore_image', namespace)

    def test_later_auto_correction_is_used_without_project_import(self):
        notebook = {'cells': [
            {'cell_type': 'code', 'source': ['def solution(value):\n',
                                             '    return value + 1\n']},
            {'cell_type': 'markdown', 'id': 'task-11', 'source': ['№12']},
            {'cell_type': 'code', 'source': ['from unavailable_project_package import filter\n',
                                             'def solution(value):\n',
                                             '    return value + 2\n']},
        ]}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'homework.ipynb'
            path.write_text(json.dumps(notebook))
            namespace = solution_namespace(path, 'solution')
        self.assertEqual(namespace['solution'](2), 4)

    def test_project_heading_still_separates_cells_without_id(self):
        notebook = {'cells': [
            {'cell_type': 'code', 'source': ['def solution(value):\n',
                                             '    return value * 2\n']},
            {'cell_type': 'markdown', 'source': ['#### **№12. Получить первое восстановление**']},
            {'cell_type': 'code', 'source': ['from unavailable_project_package import filter\n',
                                             'def restore_image(value):\n',
                                             '    return filter(value)\n']},
        ]}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'homework.ipynb'
            path.write_text(json.dumps(notebook))
            namespace = solution_namespace(path, 'solution')
        self.assertEqual(namespace['solution'](2), 4)


if __name__ == '__main__':
    unittest.main()
