from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from benchmarks.stage6_environment import source_revision


class ExperimentRevisionTests(unittest.TestCase):
    def test_archive_records_revision_without_git(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            revision = root / "benchmarks" / "source_revision.txt"
            revision.parent.mkdir()
            with patch("benchmarks.stage6_environment.subprocess.check_output") as git:
                revision.write_text("a" * 40 + "\n", encoding="ascii")
                self.assertEqual(source_revision(root), "a" * 40)
                revision.write_text("$Format:%H$\n", encoding="ascii")
                self.assertIsNone(source_revision(root))
                git.assert_not_called()

    def test_checkout_reads_head_and_tolerates_an_unavailable_git(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".git").touch()
            with patch("benchmarks.stage6_environment.subprocess.check_output") as git:
                git.return_value = "b" * 40 + "\n"
                self.assertEqual(source_revision(root), "b" * 40)
                self.assertEqual(git.call_args.kwargs["cwd"], root)
                git.side_effect = subprocess.CalledProcessError(128, ["git"])
                self.assertIsNone(source_revision(root))
