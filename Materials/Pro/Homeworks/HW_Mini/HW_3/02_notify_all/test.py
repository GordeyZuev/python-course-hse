import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from notify_all import Mailbox, notify_all


def test_repeated_and_empty():
    box = Mailbox()
    notify_all([], "нет")
    notify_all([box, box], "да")
    assert box.messages == ["да", "да"]


def test_foreign_recipients_in_order():
    log = []

    class Recorder:
        def __init__(self, name):
            self.name = name

        def send(self, text):
            log.append((self.name, text))
            return True

    class RecordingMailbox(Mailbox):
        def send(self, text):
            log.append(("почта", text))
            super().send(text)

    box = RecordingMailbox()
    notify_all(iter([Recorder("Б"), box, Recorder("А")]), "готово")
    assert log == [("Б", "готово"), ("почта", "готово"), ("А", "готово")]
    assert box.messages == ["готово"]


def test_empty_and_untrimmed_messages():
    box = Mailbox()
    for message in ["", "  начало\nконец  "]:
        notify_all(iter([box]), message)
    assert box.messages == ["", "  начало\nконец  "]


def test_falsey_unhashable_recipient_still_receives_messages():
    log = []

    class Recipient:
        __hash__ = None

        def __bool__(self):
            return False

        def send(self, text):
            log.append(text)

    recipient = Recipient()
    notify_all(iter([recipient, recipient]), "Напоминание")
    assert log == ["Напоминание", "Напоминание"], (
        "Для рассылки достаточно метода send: истинность и хеш получателя не важны"
    )
    notify_all(iter([]), "Пустая рассылка")
    assert log == ["Напоминание", "Напоминание"]


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from _run_tests import run_tests

    run_tests(globals())
