"""CLI for the PyPI distribution. The Termux Git installer stays independent."""
import importlib.metadata as metadata
import json
import shutil
import subprocess
import sys
from pathlib import Path

DIST = "kanegraffiti-termux-toolkit"
RUNTIME = Path(__file__).resolve().parent / "runtime"
MAINTENANCE = {"ttk", "ttk-update", "uninstall-toolkit"}
HELP = """Termux Toolkit (ttk)
Usage: ttk {help,list,has,run,man,root,version,status,scan,update}
  ttk run <tool> [args...]    Run a bundled Bash tool
  ttk man [category] [tool]   Read the bundled manuals
  ttk update                 Upgrade this PyPI installation
"""


def bundled_tools():
    return {
        path.stem: path
        for path in sorted((RUNTIME / "scripts").glob("*/*"))
        if path.is_file()
        and (path.suffix == ".sh" or path.name == "mini-man")
        and path.stem not in MAINTENANCE
        and path.stem != "toolkit-core"
        and not path.stem.endswith("-common")
    }


def update():
    prefix = Path(sys.prefix)
    state = prefix / "pipx_metadata.json"
    dist = metadata.distribution(DIST)
    origin = dist.read_text("direct_url.json")
    if origin:
        print("This copy was installed from source or a direct file. Update it using that source.",
              file=sys.stderr)
        return 1
    if state.is_file():
        try:
            name = json.loads(state.read_text(encoding="utf-8"))["main_package"]["package"]
        except (OSError, ValueError, KeyError, TypeError):
            name = None
        if name != DIST:
            print("Could not verify this pipx environment. Update it with the original installer.",
                  file=sys.stderr)
            return 1
        pipx = shutil.which("pipx")
        if not pipx:
            print("pipx is not on PATH. Run: pipx upgrade " + DIST, file=sys.stderr)
            return 1
        venvs = subprocess.run([pipx, "environment", "--value", "PIPX_LOCAL_VENVS"],
                               capture_output=True, text=True, check=False)
        home = venvs.stdout.strip()
        if venvs.returncode or not home or (Path(home) / DIST).resolve() != prefix.resolve():
            print("Could not match this install to the active pipx home. "
                  "Run pipx upgrade from the environment that installed it.", file=sys.stderr)
            return 1
        return subprocess.call([pipx, "upgrade", DIST])
    if sys.prefix != sys.base_prefix:
        return subprocess.call([sys.executable, "-m", "pip", "install", "--upgrade", DIST])
    print("Use pipx or a virtual environment for one-command updates. "
          "For a pip-managed install, use the original Python and installer.", file=sys.stderr)
    return 1


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    command, rest = (args[0], args[1:]) if args else ("help", [])
    tools = bundled_tools()
    if command in {"help", "-h", "--help"}:
        print(HELP, end="")
        return 0
    if command == "version":
        print(metadata.version(DIST))
        return 0
    if command == "root":
        print(RUNTIME)
        return 0
    if command == "update" and not rest:
        return update()
    if command == "list" and not rest:
        print("\n".join(sorted(tools)))
        return 0
    if command == "has" and len(rest) == 1:
        return int(rest[0] not in tools)
    aliases = {"man": "mini-man", "status": "pkg-toolkit", "scan": "antivirus-scan"}
    if command in aliases or (command == "run" and rest):
        tool = aliases[command] if command in aliases else rest.pop(0)
        if command == "status":
            rest.insert(0, "--status")
        if tool not in tools:
            print(f"Unknown toolkit tool: {tool}", file=sys.stderr)
            return 127
        bash = shutil.which("bash")
        if not bash:
            print("TTK needs Bash. In Termux, run: pkg install bash", file=sys.stderr)
            return 127
        return subprocess.call([bash, str(tools[tool]), *rest])
    print(HELP, file=sys.stderr, end="")
    return 2
