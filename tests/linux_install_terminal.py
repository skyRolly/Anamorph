"""Drive the real shell in the install suite's disposable namespace only.

The surrounding bwrap or unshare invocation owns the timeout and process tree.
The terminal is private to this child. No keystrokes go to a login session.
"""
import errno
import os
import pty
import subprocess
import sys


def main():
    if os.getcwd() != '/tmp' or os.environ.get('HOME') != '/sandbox/home':
        raise RuntimeError('installer fixture requires the private root')
    kind, answer, *command = sys.argv[1:]
    master, slave = pty.openpty()
    if kind == 'separate':
        # Both descriptors pass isatty, but the reader cannot see the terms.
        other, reader = pty.openpty()
        os.write(other, b'y\n')
        return subprocess.call(command, stdin=reader, stdout=slave)
    if kind == 'hidden':
        os.write(master, b'y\n')
        return subprocess.call(command, stdin=slave)
    if kind == 'pipe':
        return subprocess.run(command, input=b'y\n', stdout=slave).returncode
    if kind != 'terminal':
        raise ValueError(kind)

    prompts = [(b'Select [1/2]: ', b'\n')] if len(command) == 2 else []
    prompts.append((b'? [y/N] ', answer.encode()))
    with subprocess.Popen(command, stdin=slave, stdout=slave) as child:
        os.close(slave)
        output = bytearray()
        while True:
            try:
                chunk = os.read(master, 8192)
            except OSError as error:
                if error.errno == errno.EIO:  # last PTY slave closed
                    break
                raise
            if not chunk:
                break
            output.extend(chunk)
            if len(output) > 131072:
                child.kill()
                raise RuntimeError('installer exceeded terminal fixture limit')
            if prompts and output.endswith(prompts[0][0]):
                _, reply = prompts.pop(0)
                if os.write(master, reply) != len(reply):
                    child.kill()
                    raise RuntimeError('incomplete terminal response')
        sys.stdout.buffer.write(output)
        return child.wait()


if __name__ == '__main__':
    status = main()
    sys.exit(status if status >= 0 else 128 - status)
