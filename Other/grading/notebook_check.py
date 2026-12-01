"""Check one function from a submitted Big HW notebook inside the grader container."""
import ast
import json
import re
import sys
from pathlib import Path

import numpy as np


def solution_namespace(path):
    notebook = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(notebook, dict) or not isinstance(notebook.get('cells'), list):
        raise ValueError('Invalid notebook')
    namespace = {'np': np}
    for cell in notebook['cells']:
        if cell.get('cell_type') != 'code':
            continue
        source = cell.get('source', [])
        if not isinstance(source, (str, list)):
            raise ValueError('Invalid code cell')
        source = ''.join(source)
        if not re.search(r'(?m)^\s*(?:async\s+)?def\s+[A-Za-z_]\w*\s*\(',source):
            continue
        tree = ast.parse(source)
        # Notebook experiments can share a cell with helper definitions.
        # Keep definitions and literal constants, but never execute experiments.
        nodes = []
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Import, ast.ImportFrom, ast.ClassDef)):
                nodes.append(node)
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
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
    namespace = solution_namespace(filename)
    result=check_task(function, namespace.get(function), verbose=False)
    if not result['passed']:
        print(result['message'],file=sys.stderr)
        raise SystemExit(1)


if __name__ == '__main__':
    main()
