"""Bundle the canonical Bash scripts rather than keeping a second copy."""
from pathlib import Path
from shutil import copy2, copytree, ignore_patterns

from setuptools import setup
from setuptools.command.build_py import build_py


class BuildPy(build_py):
    def run(self):
        super().run()
        source = Path(__file__).resolve().parent
        runtime = Path(self.build_lib) / "ttk_cli" / "runtime"
        runtime.mkdir(parents=True, exist_ok=True)
        for name in ("scripts", "man", "tools"):
            copytree(
                source / name, runtime / name, dirs_exist_ok=True,
                ignore=ignore_patterns("test") if name == "scripts" else None,
            )
        copy2(source / "VERSION", runtime / "VERSION")


setup(cmdclass={"build_py": BuildPy})
