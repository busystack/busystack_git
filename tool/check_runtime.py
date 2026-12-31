#!/usr/bin/env python3
"""Check a packaged Linux Git runtime and its matching build symbols."""

import argparse
import os
from pathlib import Path
import re
import subprocess
import zlib


MIB = 1024 * 1024
# Headroom for compiler and architecture differences from the measured build.
MAX_RUNTIME_BYTES = 32 * MIB
MAX_ARCHIVE_BYTES = 15 * MIB
DEBUG_SECTIONS = re.compile(r'\s\.(?:z?debug|stab)')


def output(*command):
    return subprocess.check_output(command, text=True, env={**os.environ, 'LC_ALL': 'C'})


def build_id(path):
    note = output('objdump', '--full-contents', '--section=.note.gnu.build-id', path)
    _, _, contents = note.partition('Contents of section .note.gnu.build-id:\n')
    if not contents.strip():
        raise ValueError(f'Missing ELF build ID: {path}')
    return contents


def check(runtime, symbols, archive):
    unpacked = 0
    seen = set()
    checked = set()
    for path in sorted(runtime.rglob('*')):
        relative = path.relative_to(runtime)
        if path.is_symlink():
            if path.readlink().is_absolute() or not path.resolve(strict=True).is_relative_to(runtime):
                raise ValueError(f'Non-relocatable link: {relative}')
            continue
        if not path.is_file():
            continue
        if path.suffix in {'.a', '.o', '.h', '.debug', '.pdb', '.dwo'}:
            raise ValueError(f'Unexpected development artifact: {relative}')
        stat = path.stat()
        identity = stat.st_dev, stat.st_ino
        if identity in seen:
            continue
        seen.add(identity)
        unpacked += stat.st_size
        with path.open('rb') as binary:
            if binary.read(4) != b'\x7fELF':
                continue
        sections = output('readelf', '--wide', '--section-headers', path)
        if DEBUG_SECTIONS.search(sections) or not stat.st_mode & 0o111:
            raise ValueError(f'Unexpected ELF sections or permissions: {relative}')
        link = output('readelf', '--debug-dump=links', '--debug-dump=no-follow-links', path)
        debug = symbols / relative.parent / f'{path.name}.debug'
        crc = re.search(r'CRC value: 0x([0-9a-f]+)', link)
        if (f'Separate debug info file: {debug.name}\n' not in link
                or not crc or int(crc[1], 16) != zlib.crc32(debug.read_bytes())
                or build_id(path) != build_id(debug)):
            raise ValueError(f'ELF does not match its debug sidecar: {relative}')
        debug_sections = output('objdump', '--section-headers', debug)
        if not DEBUG_SECTIONS.search(debug_sections):
            raise ValueError(f'Debug sidecar has no debug sections: {debug}')
        libraries = output('ldd', path)
        if 'not found' in libraries:
            raise ValueError(f'Unresolved native libraries for {relative}:\n{libraries}')
        checked.add(relative.as_posix())

    required = {
        'bin/git', 'bin/git-shell', 'bin/scalar',
        'libexec/git-core/git-credential-libsecret',
        'libexec/git-core/git-http-backend', 'libexec/git-core/git-remote-http',
    }
    if missing := required - checked:
        raise ValueError(f'Missing runtime binaries: {sorted(missing)}')
    for alias in ('git-upload-pack', 'git-receive-pack', 'git-remote-https'):
        if not os.access(runtime / 'libexec/git-core' / alias, os.X_OK):
            raise ValueError(f'Missing executable alias: {alias}')

    compressed = archive.stat().st_size
    print(f'{len(checked)} ELF binaries, {unpacked} unpacked bytes, {compressed} archive bytes')
    if unpacked > MAX_RUNTIME_BYTES or compressed > MAX_ARCHIVE_BYTES:
        raise ValueError('Git runtime exceeds the 32 MiB unpacked or 15 MiB gzip budget')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runtime', type=Path)
    parser.add_argument('symbols', type=Path)
    parser.add_argument('archive', type=Path)
    args = parser.parse_args()
    check(args.runtime.resolve(), args.symbols.resolve(), args.archive)
