# Changelog

## 0.1.2

- Split Linux Git runtime debugging information into matching sidecar files.
  The installed runtime keeps Git's command aliases, templates, and libsecret
  credential helper.
- Check installed ELF binaries, debug-file identities, native dependencies,
  and runtime archive size in CI.

## 0.1.1

- Retry runtime verification after a failed probe and retain the original
  callback failure when stopping a Git process.
- Exclude local dependency overrides and previous output from source archives.
  Compute the source digest from the bytes included in the archive.
- Test the installed Git runtime, credential helper, license and source
  packaging in CI. Verify locked dependency resolution online and offline.
- Document GitHub dependency resolution, Linux runtime packaging and release
  qualification.
