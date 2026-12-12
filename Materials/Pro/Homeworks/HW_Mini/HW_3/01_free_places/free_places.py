# 1. Свободные места.

class Enrollment:
    def __init__(self, capacity):
        self.capacity = capacity
        self.enrolled = 0

    def enroll(self):
        if self.enrolled < self.capacity:
            self.enrolled += 1

    @property
    def free_places(self):
        ...

# Оставляйте только класс Enrollment.
# Для запуска тестов: python -m pytest test.py.
