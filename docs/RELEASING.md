# Publishing a new version

1. Add a section `## x.y.z` at the top of `CHANGELOG.md`. It becomes the release notes.
2. Run `python instalador/publica.py x.y.z`.

The script writes the number in `iris/version.py`, commits, tags `vx.y.z` and pushes. GitHub Actions then builds the installer, tries the packaged program and publishes the release. Installed copies see it within six hours.

The updater only accepts a release marked as *latest*, whose installer is called `IRIS-IMAGE-Setup-x.y.z.exe` and matches the SHA-256 published by GitHub. A *pre-release* does not reach users.
