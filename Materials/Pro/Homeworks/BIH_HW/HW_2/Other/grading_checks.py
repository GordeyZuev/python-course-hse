"""Проверки Big HW P2: те же критерии, что в ячейках ноутбука."""
import ast
import contextlib
import json
import os
import re

import numpy as np
import pandas as pd
from Other import checks

VALUES = {'first_position', 'species_counts', 'bird_counts', 'species_codes',
          'evening_index', 'sky_pattern', 'stricter', 'join_sizes'}


def namespace_for(path, name):
    notebook = json.loads(open(path, encoding='utf-8').read())
    cells = notebook['cells']
    namespace = {'np': np, 'pd': pd, 're': re, 'display': lambda *args, **kwargs: None}
    errors = []
    stop = len(cells)
    checkpoints = []
    for index, cell in enumerate(cells):
        if cell.get('cell_type') != 'code':
            continue
        try:
            tree = ast.parse(''.join(cell.get('source', [])))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
                continue
            args = node.args
            function_check = (node.func.id == 'check_task' and args
                              and isinstance(args[0], ast.Name) and args[0].id == name)
            value_check = (node.func.id == 'check' and args
                           and isinstance(args[0], ast.Constant) and args[0].value == name)
            joins_check = node.func.id == 'check_joins' and name == 'join_sizes'
            if function_check or value_check or joins_check:
                checkpoints.append(index + 1)
    if checkpoints:
        stop = max(checkpoints)
    # Replay Python exactly as the student does, including computed globals,
    # imports and helper definitions. An unfinished earlier cell must not
    # prevent checking an independent later task. Saved outputs are ignored.
    for index, cell in enumerate(cells[:stop]):
        if cell.get('cell_type') != 'code':
            continue
        source = ''.join(cell.get('source', []))
        try:
            exec(compile(source, f'{path}:cell-{index+1}', 'exec'), namespace)
        except Exception as error:
            errors.append(f'Ячейка {index+1}: {type(error).__name__}: {error}')
    return namespace, errors


def check_notebook(path, name):
    # Notebook print/display output is not evidence that a check passed.
    with open(os.devnull, 'w') as sink, contextlib.redirect_stdout(sink):
        namespace, errors = namespace_for(path, name)
        if name == 'join_sizes':
            passed = checks.check_joins(*(namespace.get(k, Ellipsis)
                                         for k in ('by_station', 'by_report', 'join_sizes')))
            if not passed:
                raise AssertionError('№14: проверьте оба соединения и их размеры')
        elif name in VALUES:
            value = namespace.get(name, Ellipsis)
            if value is Ellipsis or value is None:
                raise AssertionError(f'Нет результата {name}. ' + '; '.join(errors[-2:]))
            checks._check_value(name, value)
        else:
            function = namespace.get(name)
            if not callable(function):
                raise AssertionError(f'Не определена функция {name}')
            if not checks.check_task(function):
                raise AssertionError(f'{name}: контрольные примеры не пройдены')
