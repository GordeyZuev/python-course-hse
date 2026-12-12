"""Trusted host-side runner. Student code executes only inside disposable containers."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import selectors
import time
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from manifest import load_assignments
from deadline_policy import assess_submission


COMPLETED = b'course-tests-completed\n'


def bounded_run(command, timeout, max_bytes=4096):
    """Drain a bounded completion channel; kill noisy or stalled processes."""
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as process:
        deadline = time.monotonic() + timeout
        output = bytearray()
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            try:
                while True:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise subprocess.TimeoutExpired(command, timeout)
                    if not selector.select(remaining):
                        raise subprocess.TimeoutExpired(command, timeout)
                    chunk = os.read(process.stdout.fileno(), 4096)
                    if not chunk:
                        return process.wait(timeout=max(0.01, deadline-time.monotonic())), bytes(output)
                    output.extend(chunk)
                    if len(output) > max_bytes:
                        process.kill()
                        return -1, b''
            finally:
                if process.poll() is None:
                    process.kill()


def container_command(name, mount, memory):
    mount = Path(mount).resolve()
    return ['docker', 'run', '--name', name, '--network=none', '--read-only',
            '--cap-drop=ALL', '--security-opt=no-new-privileges', '--pids-limit=64',
            '--memory=' + memory, '--cpus=1', '--user=65534:65534',
            '--tmpfs=/tmp:rw,nosuid,size=64m', '-v', f'{mount}:/input:ro']


def inspect_state(name):
    try:
        inspected = subprocess.run(['docker', 'inspect', '--format', '{{json .State}}', name],
                                   check=True, capture_output=True, text=True, timeout=10)
        state = json.loads(inspected.stdout)
    except (subprocess.SubprocessError, ValueError) as error:
        raise RuntimeError('Cannot establish container execution status') from error
    if state.get('Status') != 'exited' or state.get('Error'):
        raise RuntimeError('Container infrastructure failed')
    return state


def remove_container(name):
    subprocess.run(['docker', 'rm', '-f', name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def run_pair(answer_command, judge_command, timeout, *, cwd=None):
    """Connect only the data streams. The host observes each exit status directly."""
    deadline = time.monotonic() + timeout
    with subprocess.Popen(answer_command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, cwd=cwd) as answer:
        try:
            with subprocess.Popen(judge_command, stdin=answer.stdout, stdout=answer.stdin,
                                  stderr=subprocess.DEVNULL, cwd=cwd) as judge:
                answer.stdin.close()
                answer.stdout.close()
                try:
                    judged = judge.wait(timeout=max(0, deadline - time.monotonic()))
                    answered = answer.wait(timeout=max(0, deadline - time.monotonic()))
                    return answered, judged
                finally:
                    if judge.poll() is None:
                        judge.kill()
        finally:
            if answer.poll() is None:
                answer.kill()


def isolated_status(work, reference, image, notebook, function):
    answer, judge = ('hse-' + os.urandom(8).hex() for _ in range(2))
    entry = ['-i', '--log-driver=none', '-w', '/input', image, 'python', '-I', '/answer_check.py']
    deadline = time.monotonic() + 60
    try:
        answered, judged = run_pair(
            container_command(answer, work, '512m') + entry + ['answer', function, notebook],
            container_command(judge, reference, '512m') + entry + ['judge', function],
            timeout=max(0, deadline - time.monotonic()),
        )
        # Attached Docker clients can exit before the daemon records container exit.
        # Wait for both containers within the original task deadline.
        subprocess.run(['docker', 'wait', answer, judge], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                       timeout=max(0, deadline - time.monotonic()))
        # A Docker CLI failure must not become a student's zero or a pass.
        answer_state, judge_state = inspect_state(answer), inspect_state(judge)
        if (answer_state['ExitCode'], judge_state['ExitCode']) != (answered, judged):
            raise RuntimeError('Container exit status mismatch')
        if judge_state.get('OOMKilled'):
            return 'failed'
        if judged not in (0, 1):
            raise RuntimeError('Trusted answer checker failed to run')
        return 'passed' if judged == 0 and answered == 0 else 'failed'
    except subprocess.TimeoutExpired:
        return 'timeout'
    finally:
        remove_container(answer)
        remove_container(judge)


def execute(hw, source, trusted, image):
    results = []
    for task in hw['tasks']:
        if task.get('mode') == 'manual':
            results.append({'id':task['id'], 'status':'manual', 'points':0})
            continue
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            reference = trusted / hw['path']
            shutil.copytree(reference, work / 'hw', ignore=shutil.ignore_patterns('__pycache__', '.venv', '.pytest_cache'))
            # Only regular solution files may cross the trust boundary.
            if hw.get('submission'):
                target = work / 'hw' / hw['submission']
                candidate = source / hw['path'] / hw['submission']
                if candidate.is_file() and not candidate.is_symlink() and candidate.resolve().is_relative_to(source.resolve()) and candidate.stat().st_size <= 20_000_000:
                    shutil.copyfile(candidate, target)
                else:
                    target.write_text('{}\n')
            else:
                for item in hw['tasks']:
                    target = work / 'hw' / item['id'] / item['solution']
                    candidate = source / hw['path'] / item['id'] / item['solution']
                    if candidate.is_file() and not candidate.is_symlink() and candidate.resolve().is_relative_to(source.resolve()):
                        shutil.copyfile(candidate, target)
                    else:
                        target.write_text('raise NotImplementedError("No solution submitted")\n')
            if hw.get('isolated_answers'):
                status = isolated_status(work / 'hw', reference, image, hw['submission'], task['function'])
            else:
                name = 'hse-' + os.urandom(8).hex()
                notebook = hw.get('submission')
                args = ['--notebook', notebook, task['function']] if notebook else [task['id']]
                command = container_command(name, work / 'hw', '512m' if notebook else '256m')
                command += ['-w', '/tmp', image, 'python', '-I', '/checker.py', *args]
                try:
                    code, output = bounded_run(command, timeout=60 if notebook else 20)
                    if code != -1:
                        inspect_state(name)
                    if output == b'course-infrastructure-error\n':
                        raise RuntimeError('Test environment could not be prepared')
                    status = 'passed' if code == 0 and output == COMPLETED else 'failed'
                except subprocess.TimeoutExpired:
                    status = 'timeout'
                finally:
                    remove_container(name)
            passed = status == 'passed'
            results.append({'id':task['id'], 'status':status, 'points':task['points'] if passed else 0})
    return results


def build_image(trusted, hw, image):
    with tempfile.TemporaryDirectory() as directory:
        context = Path(directory) / 'grading'
        shutil.copytree(trusted / 'Other/grading', context)
        (context / 'requirements.txt').write_text('\n'.join(hw.get('dependencies', [])) + '\n')
        subprocess.run(['docker', 'build', '-q', '-t', image, str(context)], check=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--hw',required=True)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--trusted',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    hw=load_assignments(args.trusted)[args.hw]
    # Receipt time comes from GitHub, supplied by trusted workflow, never commit author time.
    created=os.environ['RUN_CREATED_AT']
    deadline=os.environ.get('COURSE_DEADLINE') or hw['deadline']
    limit=int(os.environ.get('COURSE_ATTEMPTS') or hw['attempts'])
    number=int(os.environ['GITHUB_RUN_NUMBER'])
    result={'schema':1,'homework':args.hw,'sha':os.environ['GITHUB_SHA'],
            'run_id':int(os.environ['GITHUB_RUN_ID']), 'run_number':number,
            'created_at':created,'grader_sha':os.environ['GRADER_SHA'],'tasks':[]}
    late=assess_submission(hw, created, 0, deadline)['status']=='late'
    if number > limit:
        result['status']='limit'
    else:
        build_image(args.trusted, hw, 'hse-grading')
        result['tasks']=execute(hw,args.source,args.trusted,'hse-grading')
        result['score']=round(min(10,sum(t['points'] for t in result['tasks'])),2)
        result.update(assess_submission(hw, created, result['score'], deadline))
    args.output.mkdir(parents=True,exist_ok=True)
    (args.output/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    labels={'graded':'Проверено','late':'Сдано после дедлайна. Итог за эту сдачу – 0 / 10.','limit':'Лимит попыток исчерпан'}
    auto_max=round(sum(t['points'] for t in hw['tasks'] if t.get('mode','auto')=='auto'),2) if hw.get('submission') else 10
    lines=[f'## {hw["title"]}',labels[result['status']]]
    if result['status'] in ('graded','late'):
        if not late:lines.append(f'Попытка {number} / {limit}')
        if not late and result['late_days']:
            lines.append(f'Просрочка: {result["late_days"]} начатых суток. Штраф: −{result["late_penalty"]:g} балла.')
        lines += [f'Результат тестов: **{result["score"]} / {auto_max}**',f'Зачётный автоматический балл этой сдачи: **{result["credited_score"]} / {auto_max}**','', '| Задача | Балл | Статус |','|---|---:|---|']
        lines += [f'| {t["id"]} | {t["points"] if t["status"]!="manual" else "–"} | {t["status"] if t["status"]!="manual" else "Проверит ассистент"} |' for t in result['tasks']]
    lines += ['', 'Результаты доступны здесь. Ведомость обновляется раз в день.']
    Path(os.environ.get('GITHUB_STEP_SUMMARY',str(args.output/'summary.md'))).write_text('\n'.join(lines)+'\n')

if __name__=='__main__': main()
