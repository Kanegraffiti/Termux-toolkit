import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch, Mock
from types import SimpleNamespace

from ttk_cli import cli


class UpdaterTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.prefix = Path(temp.name) / cli.DIST
        self.prefix.mkdir()
        self.dist = Mock()
        self.dist.read_text.return_value = None
        for hook in (
            patch.object(cli.metadata, "distribution", return_value=self.dist),
            patch.object(cli.sys, "prefix", str(self.prefix)),
            patch.object(cli.sys, "base_prefix", "/system"),
        ):
            hook.start()
            self.addCleanup(hook.stop)

    @patch.object(cli.subprocess, "call", return_value=0)
    def test_venv(self, call):
        self.assertEqual(cli.main(["update"]), 0)
        call.assert_called_once_with(
            [cli.sys.executable, "-m", "pip", "install", "--upgrade", cli.DIST]
        )

    @patch.object(cli.subprocess, "call")
    def test_source_and_global_are_not_modified(self, call):
        self.dist.read_text.return_value = "{}"
        self.assertEqual(cli.main(["update"]), 1)
        self.dist.read_text.return_value = None
        with patch.object(cli.sys, "base_prefix", cli.sys.prefix):
            self.assertEqual(cli.main(["update"]), 1)
        call.assert_not_called()

    @patch.object(cli.shutil, "which", return_value="/usr/bin/pipx")
    @patch.object(cli.subprocess, "run")
    @patch.object(cli.subprocess, "call", return_value=0)
    def test_pipx_must_own_this_environment(self, call, run, find):
        (self.prefix / "pipx_metadata.json").write_text(
            json.dumps({"main_package": {"package": cli.DIST}})
        )
        run.return_value = SimpleNamespace(returncode=0, stdout="/wrong/venvs\n")
        self.assertEqual(cli.main(["update"]), 1)
        call.assert_not_called()
        run.return_value.stdout = str(self.prefix.parent) + "\n"
        self.assertEqual(cli.main(["update"]), 0)
        call.assert_called_once_with(["/usr/bin/pipx", "upgrade", cli.DIST])


if __name__ == "__main__":
    unittest.main()
