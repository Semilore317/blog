"""Execute external processes with incremental output consumption."""

import math
import os
import selectors
import subprocess
from collections.abc import Callable
from time import monotonic
from typing import Final


class StreamingProcessRunner:
    READ_SIZE: Final[int] = 16 * 1024  # read up to 16KiB from a ready pipe
    STDERR_LIMIT: Final[int] = 64 * 1024  # retain only the last 65KiB of diagnostics
    TERMINATION_GRACE_SECONDS: Final[float] = (
        3.0  # allows a process 3 3seconds to terminate gracefully
    )

    @classmethod
    def run(
        cls,
        arguments: tuple[str, ...],
        *,
        timeout_seconds: float,
        # callable that accepts one "bytes" argument and returns None
        on_stdout: Callable[[bytes], None],
    ) -> None:
        if not arguments or not arguments[0]:
            raise ValueError("An executable must be specified")

        if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
            raise ValueError("Timeout must be finite and positive")

        deadline = monotonic() + timeout_seconds
        stderr_tail = bytearray()

        with subprocess.Popen(
            arguments,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            shell=False,
            bufsize=0,
        ) as process:
            try:
                cls._consume_output(
                    process=process,
                    deadline=deadline,
                    on_stdout=on_stdout,
                    stderr_tail=stderr_tail,
                )

                remaining = max(0.0, deadline - monotonic())
                return_code = process.wait(timeout=remaining)

                if return_code != 0:
                    raise subprocess.CalledProcessError(
                        return_code,
                        arguments,
                        stderr=bytes(stderr_tail),
                    )

            except subprocess.TimeoutExpired as error:
                raise subprocess.TimeoutExpired(
                    arguments,
                    timeout_seconds,
                    stderr=bytes(stderr_tail),
                ) from error

            except subprocess.CalledProcessError as error:
                diagnostic = (
                    bytes(stderr_tail)
                    .decode(
                        "utf-8",
                        errors="replace",
                    )
                    .strip()
                )

                error.add_note(f"Subprocess stderr:\n{diagnostic or '(empty)'}")

                raise
            finally:
                cls._terminate(process)

    # I/O event loop
    @classmethod
    def _consume_output(
        cls,
        *,
        process: subprocess.Popen[bytes],
        deadline: float,
        on_stdout: Callable[[bytes], None],
        stderr_tail: bytearray,
    ) -> None:
        if process.stdout is None or process.stderr is None:
            raise RuntimeError("Process pipes are unavailable")

        stdout_fd = process.stdout.fileno()
        stderr_fd = process.stderr.fileno()

        os.set_blocking(stdout_fd, False)
        os.set_blocking(stderr_fd, False)

        with selectors.DefaultSelector() as selector:
            selector.register(stdout_fd, selectors.EVENT_READ)
            selector.register(stderr_fd, selectors.EVENT_READ)

            while selector.get_map():
                remaining = deadline - monotonic()

                if remaining <= 0:
                    raise subprocess.TimeoutExpired(
                        process.args,
                        0,
                    )
                events = selector.select(timeout=remaining)

                for key, _ in events:
                    if monotonic() >= deadline:
                        raise subprocess.TimeoutExpired(
                            process.args,
                            0,
                        )

                    try:
                        chunk = os.read(key.fd, cls.READ_SIZE)
                    except BlockingIOError:
                        continue

                    if not chunk:
                        selector.unregister(key.fd)
                        continue

                    if key.fd == stdout_fd:
                        on_stdout(chunk)
                    else:
                        cls._append_diagnostic(
                            stderr_tail,
                            chunk,
                        )

    @classmethod
    def _append_diagnostic(
        cls,
        buffer: bytearray,  # using bytearray instead of bytes since it's mutable
        chunk: bytes,
    ) -> None:
        buffer.extend(chunk)

        excess = len(buffer) - cls.STDERR_LIMIT

        if excess > 0:
            del buffer[:excess]

    @classmethod
    def _terminate(
        cls,
        process: subprocess.Popen[bytes],
    ) -> None:
        if process.poll() is not None:
            return

        process.terminate()

        try:
            process.wait(
                timeout=cls.TERMINATION_GRACE_SECONDS,
            )

        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
