"""Host wiring and attribution tests that do not require a Docker daemon."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import worker


class IsolatedWorkerTest(unittest.TestCase):
    def test_relative_checkout_is_a_bind_mount_not_a_named_volume(self):
        mount = Path('trusted/Materials/HW')
        command = worker.container_command('test', mount, '512m')
        self.assertEqual(command[command.index('-v') + 1], f'{mount.resolve()}:/input:ro')

    def test_only_judge_verdict_earns_points_and_mounts_are_separate(self):
        hw = {'path': 'hw', 'submission': 'work.ipynb', 'isolated_answers': True,
              'tasks': [{'id': '01', 'function': 'example', 'points': 0.4}]}
        with tempfile.TemporaryDirectory() as directory:
            trusted = Path(directory) / 'trusted'
            source = Path(directory) / 'student'
            for root, content in ((trusted, 'template'), (source, 'submission')):
                (root / 'hw').mkdir(parents=True)
                (root / 'hw/work.ipynb').write_text(content)
            for verdict, points in ((1, 0), (0, 0.4)):
                with self.subTest(verdict=verdict):
                    def run_pair(answer, judge, timeout):
                        for command, expected in ((answer, 'submission'), (judge, 'template')):
                            mount = command[command.index('-v') + 1]
                            path, target, mode = mount.rsplit(':', 2)
                            self.assertEqual((target, mode), ('/input', 'ro'))
                            self.assertEqual((Path(path) / 'work.ipynb').read_text(), expected)
                            self.assertEqual(command.count('-v'), 1)
                        self.assertEqual(judge[-2:], ['judge', 'example'])
                        self.assertEqual(answer[-3:], ['answer', 'example', 'work.ipynb'])
                        self.assertNotEqual(answer[answer.index('--name') + 1],
                                            judge[judge.index('--name') + 1])
                        return 0, verdict

                    with patch.object(worker, 'run_pair', run_pair), patch.object(
                        worker, 'inspect_state', side_effect=[{'ExitCode': 0}, {'ExitCode': verdict}]
                    ), patch.object(worker.subprocess, 'run'), patch.object(worker, 'remove_container') as cleanup:
                        result = worker.execute(hw, source, trusted, 'test-image')
                    self.assertEqual(result[0]['points'], points)
                    self.assertEqual(cleanup.call_count, 2)

    def test_client_exit_does_not_mean_container_has_exited(self):
        finished = set()

        def wait(command, **kwargs):
            self.assertEqual(command[:2], ['docker', 'wait'])
            self.assertEqual(kwargs['timeout'], 10)
            finished.update(command[2:])

        def inspect(name):
            if name not in finished:
                raise RuntimeError('Container is still running')
            return {'ExitCode': 1}

        with patch.object(worker.time, 'monotonic', side_effect=[100, 100, 150]), \
             patch.object(worker, 'run_pair', return_value=(1, 1)), \
             patch.object(worker.subprocess, 'run', side_effect=wait), \
             patch.object(worker, 'inspect_state', side_effect=inspect), \
             patch.object(worker, 'remove_container') as cleanup:
            status = worker.isolated_status('/student', '/trusted', 'image', 'hw.ipynb', 'example')
        self.assertEqual(status, 'failed')
        self.assertEqual(len(finished), 2)
        self.assertEqual(cleanup.call_count, 2)

    def test_wait_timeout_cleans_up_both_containers(self):
        with patch.object(worker, 'run_pair', return_value=(0, 0)), \
             patch.object(worker.subprocess, 'run', side_effect=subprocess.TimeoutExpired('docker wait', 1)), \
             patch.object(worker, 'inspect_state') as inspect, \
             patch.object(worker, 'remove_container') as cleanup:
            status = worker.isolated_status('/student', '/trusted', 'image', 'hw.ipynb', 'example')
        self.assertEqual(status, 'timeout')
        inspect.assert_not_called()
        self.assertEqual(cleanup.call_count, 2)

    def test_failed_wait_is_not_a_student_zero(self):
        with patch.object(worker, 'run_pair', return_value=(0, 0)), \
             patch.object(worker.subprocess, 'run', side_effect=subprocess.CalledProcessError(1, 'docker wait')), \
             patch.object(worker, 'remove_container') as cleanup:
            with self.assertRaises(subprocess.CalledProcessError):
                worker.isolated_status('/student', '/trusted', 'image', 'hw.ipynb', 'example')
        self.assertEqual(cleanup.call_count, 2)
