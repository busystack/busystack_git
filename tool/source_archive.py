#!/usr/bin/env python3
"""Create a deterministic, source-complete package archive (no build/cache data)."""
import argparse
import gzip
import hashlib
import io
from pathlib import Path
import tarfile
from tempfile import NamedTemporaryFile

EXCLUDED = {
    '.git', '.dart_tool', 'build', 'coverage', '__pycache__', '.idea', '.vscode',
    '.codex', '.agents', 'pubspec_overrides.yaml',
}

def files(root, *, output=None):
    for path in sorted(root.rglob('*')):
        relative = path.relative_to(root)
        if path == output or any(part in EXCLUDED for part in relative.parts) or path.suffix in {'.pyc', '.pyo', '.pyd', '.log', '.snap'}:
            continue
        if path.is_symlink():
            raise ValueError(f'Source archives require regular files: {relative}')
        if path.is_file():
            yield path

def tree_digest(root, *, output=None):
    digest = hashlib.sha256()
    for path in files(root, output=output):
        update_digest(digest, path.relative_to(root), path.stat().st_mode, path.read_bytes())
    return digest.hexdigest()

def update_digest(digest, relative, mode, body):
    digest.update(relative.as_posix().encode() + b'\0')
    digest.update(b'x' if mode & 0o111 else b'-')
    digest.update(hashlib.sha256(body).digest())

def archive(root, output):
    root = root.resolve()
    output = output.parent.resolve() / output.name
    if output.is_symlink():
        raise ValueError(f'Archive output must not be a symlink: {output}')
    tree_hash = hashlib.sha256()
    payload = io.BytesIO()
    with gzip.GzipFile(fileobj=payload, mode='wb', mtime=0) as compressed, \
            tarfile.open(fileobj=compressed, mode='w', format=tarfile.PAX_FORMAT) as tar:
        for path in files(root, output=output):
            relative = path.relative_to(root)
            body = path.read_bytes()
            entry = tarfile.TarInfo(f'{root.name}/{relative.as_posix()}')
            entry.size = len(body)
            entry.mode = 0o755 if path.stat().st_mode & 0o111 else 0o644
            entry.uid = entry.gid = entry.mtime = 0
            tar.addfile(entry, io.BytesIO(body))
            update_digest(tree_hash, relative, entry.mode, body)
    output.parent.mkdir(parents=True, exist_ok=True)
    data = payload.getvalue()
    with NamedTemporaryFile(dir=output.parent, delete=False) as temporary:
        staging = Path(temporary.name)
        try:
            temporary.write(data)
            temporary.close()
            staging.replace(output)
        finally:
            staging.unlink(missing_ok=True)
    return {'sha256': hashlib.sha256(data).hexdigest(), 'tree_sha256': tree_hash.hexdigest()}

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    for key, value in archive(args.package, args.output).items():
        print(f'{key}={value}')
