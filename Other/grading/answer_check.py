"""One entry point per container. Only the answer container opens the submission."""
import os
from pathlib import Path
import shutil
import sys
import tempfile

# Under python -I imports are limited to the grader image and the mounted HW.
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from answer_wire import pack, ProtocolError, receive, send, unpack
except ImportError:
    if __name__ == '__main__' and sys.argv[1:2] == ['judge']:
        sys.exit(2)
    raise


def serve(notebook, name, reader, writer):
    from Other.grading_checks import namespace_for
    namespace, _ = namespace_for(notebook, name)
    while True:
        try:
            request = receive(reader)
        except EOFError:
            return
        if request == 'done':
            return
        if request == 'value':
            result = (tuple(namespace[k] for k in ('by_station', 'by_report', 'join_sizes'))
                      if name == 'join_sizes' else namespace[name])
            send(writer, ['result', pack(result), []])
            continue
        args = unpack(request)
        try:
            result = namespace[name](*args)
        except ValueError:
            send(writer, ['value-error'])
        else:
            send(writer, ['result', pack(result), pack_tables(args)])


def pack_tables(args):
    import pandas as pd
    return [pack(arg) for arg in args if isinstance(arg, (pd.Series, pd.DataFrame))]


def judge(name, reader, writer):
    from Other import checks
    from Other.grading_checks import VALUES

    def request(message, inputs):
        send(writer, message)
        try:
            reply = receive(reader)
            if reply != ['value-error']:
                tag, value, after = reply
                if tag != 'result' or after != inputs:
                    raise ProtocolError('Missing answer or changed input')
                return unpack(value)
        except Exception as error:
            # A malformed response must never satisfy an expected ValueError.
            raise ProtocolError('Invalid answer') from error
        raise ValueError('Solution raised ValueError')

    if name in VALUES:
        value = request('value', [])
        if name == 'join_sizes':
            if not checks.check_joins(*value):
                raise AssertionError('Incorrect joins')
        else:
            checks._check_value(name, value)
    else:
        def remote(*args):
            return request(pack(args), pack_tables(args))
        remote.__name__ = name
        if not checks.check_task(remote):
            raise AssertionError('Incorrect function result')


def main():
    role, name, *notebook = sys.argv[1:]
    sys.path.insert(0, os.getcwd())
    # Ordinary notebook and public-test output must not enter the data channel.
    with os.fdopen(os.dup(1), 'wb', buffering=0) as writer, open(os.devnull, 'w') as sink:
        os.dup2(sink.fileno(), 1)
        if role == 'judge' and not notebook:
            # Load the course's dependencies and fixture module before grading.
            from Other import checks, grading_checks
            if name not in grading_checks.VALUES and not callable(getattr(checks, '_' + name, None)):
                raise RuntimeError('Missing trusted test')
            try:
                judge(name, sys.stdin.buffer, writer)
            except (FileNotFoundError, ImportError):
                raise
            except Exception:
                return 1
            finally:
                # Close the conversation explicitly. Docker's attached stdin
                # does not have to observe peer EOF for either side to exit.
                try:
                    send(writer, 'done')
                except BrokenPipeError:
                    pass
        elif role == 'answer' and len(notebook) == 1:
            with tempfile.TemporaryDirectory() as directory:
                # Match the ordinary checker: notebook experiments may write
                # in their working directory. This copy exists only here.
                work = Path(directory) / 'hw'
                shutil.copytree(Path.cwd(), work)
                os.chdir(work)
                sys.path.insert(0, str(work))
                serve(notebook[0], name, sys.stdin.buffer, writer)
        else:
            raise ValueError('Invalid grading role')


if __name__ == '__main__':
    try:
        status = main()
    except Exception:
        # Distinguish broken judge setup from an incorrect student answer.
        status = 2 if sys.argv[1:2] == ['judge'] else 1
    sys.exit(status)
