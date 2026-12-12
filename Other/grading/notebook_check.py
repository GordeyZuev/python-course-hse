"""Check one function from a submitted Big HW notebook inside the grader container."""
import ast
import json
import re
import sys
from pathlib import Path

import numpy as np


def solution_namespace(path, target=None):
    notebook = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(notebook, dict) or not isinstance(notebook.get('cells'), list):
        raise ValueError('Invalid notebook')
    namespace = {'np': np}
    in_project = False
    for cell in notebook['cells']:
        heading = ''
        if cell.get('cell_type') == 'markdown':
            raw_heading = cell.get('source', [])
            if isinstance(raw_heading, (str, list)):
                heading = ''.join(raw_heading)
        if cell.get('id') == 'task-11' or re.search(r'(?m)^#{1,6}\s+\*\*№12\.', heading):
            # The project starts after task 11. Ignore its unrelated imports,
            # but still allow a later correction of the function under test.
            in_project = True
            if target is None:
                break
        if cell.get('cell_type') != 'code':
            continue
        source = cell.get('source', [])
        if not isinstance(source, (str, list)):
            raise ValueError('Invalid code cell')
        source = ''.join(source)
        # The setup cell contains %matplotlib inline along with imports.
        # Cell magics are notebook syntax, not Python, and are not needed by
        # extracted functions.
        source = '\n'.join(line for line in source.splitlines()
                           if not line.lstrip().startswith(('%', '!')))
        if in_project and not re.search(r'(?m)^\s*(?:async\s+)?def\s+'+re.escape(target)+r'\s*\(',source):
            continue
        if not re.search(r'(?m)^\s*(?:(?:async\s+)?def\s+[A-Za-z_]\w*\s*\(|(?:from\s+\S+\s+)?import\s+)',source):
            continue
        try:
            tree = ast.parse(source)
        except SyntaxError:
            # A malformed unrelated cell must not fail every function. If
            # the requested solution is malformed, it will be absent here.
            continue
        # Notebook experiments can share a cell with helper definitions.
        # Keep definitions and literal constants, but never execute experiments.
        nodes = []
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Import, ast.ImportFrom, ast.ClassDef)):
                if not in_project or isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):
                    nodes.append(node)
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                if in_project:
                    continue
                try:
                    ast.literal_eval(node.value)
                except (ValueError, TypeError, SyntaxError):
                    continue
                nodes.append(node)
        exec(compile(ast.Module(body=nodes, type_ignores=[]), path, 'exec'), namespace)
    return namespace


def main():
    filename, function = sys.argv[1:]
    sys.path.insert(0, str(Path(filename).resolve().parent))
    from Other import grading_checks
    if hasattr(grading_checks, "check_notebook"):
        grading_checks.check_notebook(filename, function)
        return
    check_task = grading_checks.check_task
    namespace = solution_namespace(filename, function)
    result=check_task(function, namespace.get(function), verbose=False)
    if not result['passed']:
        print(result['message'],file=sys.stderr)
        raise SystemExit(1)


if __name__ == '__main__':
    main()
