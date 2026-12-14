"""Discover and identify the installed video toolchain"""

from pathlib import Path
from shutil import which

from blog_media.core.services.process_runner import ProcessRunner
from blog_media.videos.models.executable_info import ExecutableInfo
from blog_media.videos.models.video_toolchain import VideoToolchain


class VideoEnvironment:
    @staticmethod
    def detect() -> VideoToolchain:
        return VideoToolchain(
            ffmpeg=VideoEnvironment._inspect_executable("ffmpeg"),
            ffprobe=VideoEnvironment._inspect_executable("ffprobe"),
        )

    @staticmethod
    def _inspect_executable(name: str) -> ExecutableInfo:
        executable = which(name)

        if executable is None:
            raise FileNotFoundError(f"Required executable not found in PATH: {name}")

        path = Path(executable).resolve(strict=True)

        result = ProcessRunner.run(
            (str(path), "-version"),
            timeout_seconds=10,
        )

        build_information = result.stdout.decode("utf-8").strip()
        lines = build_information.splitlines()

        if not lines:
            raise RuntimeError(f"{name} returned no version information")

        header = lines[0].split()

        if len(header) < 3 or header[:2] != [name, "version"]:
            raise RuntimeError(f"Unexpected version header from {name}: {lines[0]}")

        return ExecutableInfo(path=path, version=header[2], build_information=build_information)
