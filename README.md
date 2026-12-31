# BusyStack Git engine

`busystack_git` runs Git workflows for Linux desktop applications. It provides
repository discovery, status and watch subscriptions, staging, commits, branches,
history, diffs, worktrees, submodules, network operations and conflict resolution.
The package is independent of Flutter and keeps each request bound to a repository.

## Installation

Use Dart 3.12.1 or later. Add the GitHub dependency to your application's
`pubspec.yaml` and commit the resolved application lockfile.

```yaml
dependencies:
  busystack_git:
    git:
      url: https://github.com/busystack/busystack_git.git
      tag_pattern: v{{version}}
    version: ^0.1.2
```

Use the same Git URL and tag pattern when another package in the graph also
depends on the engine. For local co-development, add a path override to an
uncommitted `pubspec_overrides.yaml` in the application.

## Read a repository

```dart
import 'package:busystack_git/busystack_git.dart';

Future<GitSnapshot?> readStatus(String path) async {
  final client = BackgroundGitClient();
  try {
    final repository = await client.discover(path);
    return repository == null ? null : await client.status(repository);
  } finally {
    await client.close();
  }
}
```

`GitClient` exposes discovery, status, content, history and mutations.
`GitWorkflowClient` exposes typed creation and workflow inspection requests.
`GitPatchClient` produces patches between explicit content versions.
`BackgroundGitClient` owns an isolate for in-process hosts. A daemon can use
`GitEngine` behind its own authenticated transport. Keep a client for the
lifetime of its attachment and close it when that attachment retires.

Configure a repository-scoped authorization callback before running workflows
that can invoke Git hooks, filters, credential helpers or signing programs.
Supply a prompt handler when the host supports interactive credentials or
editors. Restricted reads keep Git's ownership checks and disable executable
repository features. Use the original `RepoPath` for file actions and the
returned review tokens for mutations. Refresh and reconcile an uncertain
outcome before offering a retry. See [engine contracts](docs/engine-contracts.md).

## Linux runtime

Linux 5.3 or newer with pidfds, the native `busystack-git-helper`, and Git 2.56
or newer are required. The helper supervises Git process groups and supports
byte-sensitive filenames and operation-bound prompts. Package both the helper
and the relocatable Git runtime with the application. OpenSSH and configured
signing programs are separate runtime inputs.

The CMake build verifies the SHA-256 of the official Git source bundled in
`native/vendor/`, then builds it offline with the upstream Makefile. The build
includes Git's libsecret credential helper. It requires CMake 3.24+, Ninja,
Make, a C compiler, GNU binutils, pkg-config and development headers for
zlib, libcurl, OpenSSL, Expat and libsecret. The install step puts Git under
`libexec/git-runtime` and the first-party helper under `libexec/busystack`
by default.

```sh
python3 tool/build_runtime.py --build-dir /tmp/busystack-git-native
cmake --install /tmp/busystack-git-native --prefix /tmp/busystack-git-install --component Runtime
```

The upstream Makefile builds Git with its default optimization flags. After
upstream installation, GNU objcopy saves the debug sections under
`git-runtime-symbols/` in the build directory and adds a GNU debug link to
each stripped ELF executable. Retain these sidecars with the matching build
when shipping a runtime. A debugger can load a sidecar from the executable's
`.debug/` directory. CI retains the sidecars as a separate artifact and
checks their build IDs and debug-link checksums against the packaged runtime.

Only the upstream runtime install tree is packaged. Git's executables and
aliases, shell completion, merge-tool scripts, templates and license stay in
that tree. Build objects, headers, source, and debug sidecars stay outside it.
CI limits the runtime to 32 MiB of unpacked file data and a 15 MiB tar.gz.
The native runtime build and its qualification workflow target Linux. The
ELF processing is part of this build, and the workflow produces no Windows
runtime artifact.

## Development

```sh
export BUSYSTACK_GIT_EXECUTABLE=/tmp/busystack-git-install/libexec/git-runtime/bin/git
export BUSYSTACK_GIT_HELPER_PATH=/tmp/busystack-git-install/libexec/busystack/busystack-git-helper
export BUSYSTACK_TEST_GIT="$BUSYSTACK_GIT_EXECUTABLE"
export BUSYSTACK_TEST_GIT_256="$BUSYSTACK_GIT_EXECUTABLE"
dart pub get --enforce-lockfile
dart format --output=none --set-exit-if-changed .
dart analyze
dart run tool/check_git.dart
dart test
dart test test/configured_hooks_fixture.dart test/ssh_transport_fixture.dart
python3 tool/test_source_archive.py
```

The tests create disposable repositories. The SSH fixture requires OpenSSH
client tools and `sshd`. It starts a loopback server and writes a temporary
authorized public key in a private directory under the current account home.
Use `BUSYSTACK_TEST_SSHD` to select another installed server executable.
Use `dart pub get --offline --enforce-lockfile` once the package cache is
populated. Build the native runtime from the bundled archive without network
access. For a source bundle, run `python3 tool/source_archive.py . OUTPUT` from
a clean checkout and place the output outside its source directory.

## Releases

Create `release/vX.Y.Z` and update the pubspec version and changelog. Qualify
the release candidate and downstream packages, then open a pull request to
`main`. Squash and merge after the pull request checks pass. After CI passes
on `main`, tag the merged commit as `vX.Y.Z` and publish its GitHub Release.
Check the tag's source archive and verify the tag through Dart Pub Git
resolution before updating downstream packages.

## License

The engine and first-party helper are [Apache-2.0](LICENSE). Upstream Git
is separately licensed. Preserve its corresponding source and license terms
when shipping the runtime. [Git copying terms](native/vendor/GIT-COPYING)
