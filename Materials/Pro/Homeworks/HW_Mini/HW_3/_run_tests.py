"""Запуск тех же функций test_*, которые собирает pytest, через python test.py."""

import unittest
from inspect import isfunction


def run_tests(namespace):
    cases = unittest.TestSuite(
        unittest.FunctionTestCase(function)
        for name, function in namespace.items()
        if name.startswith("test_") and isfunction(function)
    )
    if not cases.countTestCases():
        raise RuntimeError("В файле нет тестов")
    result = unittest.TextTestRunner(verbosity=2, failfast=False).run(cases)
    if not result.wasSuccessful():
        raise SystemExit(1)
    print("Все проверки прошли.")
