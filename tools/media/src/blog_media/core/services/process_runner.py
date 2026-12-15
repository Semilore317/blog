"""Execute external processes with explicit execution policies."""

import math
import subprocess


class ProcessRunner:
    @staticmethod
    def run(
        arguments: tuple[str, ...],
        *,
        timeout_seconds: float,
    ) -> subprocess.CompletedProcess[bytes]:
        if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
            raise ValueError("Timeout must be finite and positive")

        if not arguments or not arguments[0]:
            raise ValueError("An executable must be specified")

        try:
            return subprocess.run(
                arguments,
                # prevent the child from inheriting terminal input
                # reads from stdin immediately return EOF, preventing
                # interactive prompts from blocking the automated pipeline.
                stdin=subprocess.DEVNULL,  # /dev/null
                capture_output=True,
                check=True,
                timeout=timeout_seconds,
                shell=False,
            )
        except subprocess.CalledProcessError as error:
            diagnostic = error.stderr.decode(
                "utf-8",
                errors="replace",
            ).strip()

            error.add_note(f"Subprocess stderr:\n{diagnostic or '(empty)'}")

            raise
