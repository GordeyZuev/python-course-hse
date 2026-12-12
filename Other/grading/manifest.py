"""The sole homework configuration reader, shared by local grading and releases."""
import datetime as dt
import json
import math
from pathlib import Path
import re


def component(value):
    return isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]*', value) and value not in ('.', '..')


def load_assignments(root):
    root = Path(root).resolve()
    assignments = {}
    for config in sorted((root / 'Materials').rglob('homework.json')):
        # Ignore local virtual environments and symlinked directories.
        if any(part.startswith('.') for part in config.relative_to(root).parts):
            continue
        if config.is_symlink() or not config.resolve().is_relative_to(root):
            raise ValueError(f'Configuration outside course: {config}')
        value = json.loads(config.read_text(encoding='utf-8'))
        if not isinstance(value, dict) or type(value.get('enabled')) is not bool:
            raise ValueError(f'{config}: enabled must be true or false')
        if not value['enabled']:
            continue
        unknown = value.keys() - {'id', 'enabled', 'title', 'deadline', 'soft_deadline', 'late_penalty_per_day', 'attempts', 'tasks', 'dependencies', 'submission', 'isolated_answers'}
        if unknown:
            raise ValueError(f'{config}: unknown settings: {sorted(unknown)}')
        key = value.get('id')
        if not isinstance(key, str) or not re.fullmatch(r'[a-z][a-z0-9]*(-[a-z0-9]+)*', key) or key in assignments:
            raise ValueError(f'{config}: invalid or duplicate homework id')
        if not isinstance(value.get('title'), str) or not value['title'].strip():
            raise ValueError(f'{key}: title is required')
        try:
            deadline = dt.datetime.fromisoformat(value['deadline'].replace('Z', '+00:00'))
        except (KeyError, TypeError, AttributeError, ValueError) as error:
            raise ValueError(f'{key}: deadline must be an ISO date and time with a timezone') from error
        if deadline.tzinfo is None:
            raise ValueError(f'{key}: deadline needs a timezone')
        if 'soft_deadline' in value or 'late_penalty_per_day' in value:
            try:
                soft = dt.datetime.fromisoformat(value['soft_deadline'].replace('Z', '+00:00'))
            except (KeyError, TypeError, AttributeError, ValueError) as error:
                raise ValueError(f'{key}: soft_deadline needs an ISO date with a timezone') from error
            if soft.tzinfo is None or soft >= deadline:
                raise ValueError(f'{key}: soft_deadline needs a timezone and must precede deadline')
            rate = value.get('late_penalty_per_day')
            if type(rate) not in (int, float) or not math.isfinite(rate) or not 0 < rate <= 10:
                raise ValueError(f'{key}: late_penalty_per_day must be positive and at most 10')
            if value.get('submission'):
                raise ValueError(f'{key}: soft deadlines currently apply to mini homework only')
        if type(value.get('attempts')) is not int or value['attempts'] < 1:
            raise ValueError(f'{key}: attempts must be a positive integer')
        tasks = value.get('tasks')
        if not isinstance(tasks, list) or not tasks:
            raise ValueError(f'{key}: at least one task is required')
        notebook = value.get('submission')
        if 'isolated_answers' in value and (not notebook or type(value['isolated_answers']) is not bool):
            raise ValueError(f'{key}: isolated_answers requires a notebook and a boolean value')
        if notebook is not None:
            if not component(notebook) or not notebook.endswith('.ipynb') or not (config.parent / notebook).is_file():
                raise ValueError(f'{key}: submission must name an existing notebook')
            if not (config.parent / 'Other/grading_checks.py').is_file():
                raise ValueError(f'{key}: notebook needs Other/grading_checks.py')
        seen = set()
        seen_functions = set()
        for task in tasks:
            fields = {'id', 'label', 'points', 'bonus', 'function', 'mode'} if notebook else {'id', 'label', 'points', 'bonus', 'solution'}
            if not isinstance(task, dict) or task.keys() != fields:
                raise ValueError(f'{key}: invalid task fields')
            if not component(task['id']) or task['id'] in seen:
                raise ValueError(f'{key}: invalid or duplicate task id')
            seen.add(task['id'])
            if notebook:
                if task['mode'] not in ('auto', 'manual') or (task['mode']=='auto' and not component(task['function'])) or (task['mode']=='manual' and task['function'] is not None):
                    raise ValueError(f'{key}: invalid notebook task mode or function')
                if task['mode']=='auto':
                    if task['function'] in seen_functions:raise ValueError(f'{key}: duplicate notebook function')
                    seen_functions.add(task['function'])
            elif not component(task['solution']) or not task['solution'].endswith('.py') or task['solution'] == 'test.py':
                raise ValueError(f'{key}: solution must be a Python filename other than test.py')
            if type(task['points']) not in (int, float) or not math.isfinite(task['points']) or not 0 < task['points'] <= 10:
                raise ValueError(f'{key}: invalid task points')
            if type(task['bonus']) is not bool or not isinstance(task['label'], str) or not task['label'].strip():
                raise ValueError(f'{key}: invalid task label or bonus')
            if not notebook:
                for name in (task['solution'], 'test.py'):
                    path = config.parent / task['id'] / name
                    if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(config.parent.resolve()):
                        raise ValueError(f'{key}: missing or unsafe file: {path}')
        dependencies = value.get('dependencies', [])
        if not isinstance(dependencies, list) or any(not isinstance(item, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*==[A-Za-z0-9][A-Za-z0-9_.+!-]*', item) for item in dependencies):
            raise ValueError(f'{key}: dependencies must be pinned package==version strings')
        assignments[key] = {k: v for k, v in value.items() if k not in ('id', 'enabled')}
        assignments[key].update(path=config.parent.relative_to(root).as_posix(), dependencies=dependencies)
        if any(char in assignments[key]['path'] for char in '*?[]\n\r'):
            raise ValueError(f'{key}: homework path must not contain GitHub glob characters or newlines')
    if not assignments:
        raise ValueError('No enabled homework.json found under Materials')
    folders = [hw['path'] for hw in assignments.values()]
    if any(a != b and a.startswith(b + '/') for a in folders for b in folders):
        raise ValueError('Homework folders must not be nested inside each other')
    return assignments


if __name__ == '__main__':
    result = load_assignments(Path(__file__).resolve().parents[2])
    print(json.dumps(result, ensure_ascii=False, indent=2))
