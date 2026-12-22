"""Regression coverage for deterministic source packaging."""
import hashlib
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
import unittest

from source_archive import archive, tree_digest


class SourceArchiveTest(unittest.TestCase):
    def test_rebuild_excludes_local_overrides_and_previous_output(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary) / 'busystack_git'
            root.mkdir()
            (root / 'pubspec.yaml').write_text('name: busystack_git\n')
            (root / 'pubspec_overrides.yaml').write_text('dependency_overrides: {}\n')
            (root / '.dart_tool').mkdir()
            (root / '.dart_tool/package_config.json').write_text('{}')
            script = root / 'build.sh'
            script.write_text('#!/bin/sh\n')
            script.chmod(0o755)

            output = root / 'source.tar.gz'
            expected_tree = tree_digest(root)
            first = archive(root, output)
            self.assertEqual(first, archive(root, output))
            self.assertEqual(first['sha256'], hashlib.sha256(output.read_bytes()).hexdigest())
            self.assertEqual(first['tree_sha256'], expected_tree)
            with tarfile.open(output) as package:
                self.assertEqual(package.getnames(), [
                    'busystack_git/build.sh', 'busystack_git/pubspec.yaml',
                ])
                self.assertEqual(package.getmember('busystack_git/build.sh').mode, 0o755)


if __name__ == '__main__':
    unittest.main()
