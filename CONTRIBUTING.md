# Contributing to Tongs

The conventions are the same as in
[Anvil](https://github.com/happy-dwarf-team/anvil/blob/main/CONTRIBUTING.md);
this file lists what differs.

## Pull requests and titles

Every change goes to `main` through a squash-merged pull request whose title is
a [Conventional Commit](https://www.conventionalcommits.org/) (checked by the
`pr-title` workflow); the title becomes the commit on `main` and the changelog
entry. Types and their effect on the version:

| Type                                  | Release | Changelog                          |
| ------------------------------------- | ------- | ---------------------------------- |
| `feat`                                | minor   | Features                           |
| `fix`, `perf`, `revert`               | patch   | Bug Fixes / Performance / Reverts  |
| `build`                               | patch   | Build                              |
| `docs`, `refactor`, `test`, `ci`, `chore` | none | hidden                           |

A release is proposed only when the changelog would get a visible entry;
commits of hidden types alone never start one and ship with the next release.

Scopes: the area of the plugin (`pipe`, `state`, `input`, `cursor`, `window`,
`threads`, `screenshot`, `client`), `mcp` (the MCP server in `mcp/`), `config`,
`plugin` (manifest, packaging).
A new command is a `feat`; a command that sends input to the game says so in
the description. Breaking changes (a command or answer field renamed or
removed, a config key renamed, a different Anvil requirement) take `!` and a
`BREAKING CHANGE:` paragraph; before 1.0.0 they bump the minor version.

A change to the addresses or code patterns the plugin relies on updates
`plugin/symbols.toml` (an address, the digest of its bytes and the offsets in
them as `values`, each with `is` when every build has the same number; the
code takes every number from there) and [docs/design.md](docs/design.md), and
says how it was checked in the game. Run `anvil check plugin --exe <eu4.exe>`
(or build `tongs-check` with `-DEU4_EXE=<eu4.exe>`) with the `eu4.exe` of each
build in `builds` to verify the symbols against the game and rewrite
`plugin/symbols.lock`, and commit the lock with the change: CI cannot read the
game and fails when the lock does not match `symbols.toml`.

**Game code and names.** This repository holds no code of eu4.exe and no names from its debug symbols.
`symbols.toml` verifies each address with `sha256` and `size`, not with the game's bytes; write `bytes` while you
work and run Anvil's `tools/symbols-to-digest.py` before you commit. Name the game's functions, classes and
fields by their address and what they do, unless eu4.exe itself shows the name (its RTTI or its own log and
assert texts). Our own symbol keys, addresses, offsets and signatures are fine.

## Versions and releases

[release-please](https://github.com/googleapis/release-please) maintains a
`chore(main): release x.y.z` pull request that bumps `version.txt`, the
`version` in `plugin/plugin.toml`, `mcp/` and `workshop/descriptor.mod`, and
`CHANGELOG.md`. Merging it tags `vX.Y.Z` and creates a **draft** GitHub
release; the release workflow then builds the tag and attaches
`tongs-windows-x64.zip` (the `tongs/` plugin folder) and `SHA256SUMS.txt` with
a build provenance attestation to the draft, and publishes it once they are
attached. The approval of a release is the merge of its pull request. Publishing
makes the release public, rebuilds anvil.happydwarf.dev and happydwarf.dev
(`website.yml`) and, when it is turned on, publishes the Steam Workshop mod
after the maintainer approves the `steam-workshop` deployment (see
[docs/workshop.md](docs/workshop.md)). The workflow publishes with the
`RELEASE_PLEASE_TOKEN` secret, since a release published with `GITHUB_TOKEN`
starts no workflow; without the secret the draft stays, with its files, for a
maintainer to publish on GitHub.

Before it attests the zip, the release workflow stops, leaving the draft
unpublished, when release-please released another commit than the one the run
started from (two pushes close together), and when the zip's `plugin.toml` has
another `id`, `version` or `repository` than the plugin folder, the tag and this
repository: Anvil's team's list could not list such a release. Releases are
immutable (a repository setting): once published, a release's assets and tag
cannot change, so a broken release is fixed by a new version.

Do not edit `version.txt`, the manifest or descriptor `version` or `CHANGELOG.md` by hand;
CMake refuses to configure when `version.txt` and `plugin/plugin.toml`
disagree. To force a version, put `Release-As: x.y.z` in a commit body.

## Building and testing

Visual Studio 2022 (or Build Tools) with the C++ workload, CMake 3.25 or newer, Git.
Tongs builds with the
[Anvil SDK](https://github.com/happy-dwarf-team/anvil/blob/main/sdk/README.md)
(`anvil_add_plugin`, `anvil gen`, `anvil check`). The first configure downloads the SDK
archive of the Anvil release that `cmake/AnvilSdk.cmake` pins (checked against its
SHA-256) into `build/_deps/anvil_sdk-src`. `-DTONGS_ANVIL_SDK=<sdk>` uses an unpacked
SDK instead, for example one installed from a local Anvil checkout
(`cmake --install <anvil build> --component sdk`).

```powershell
cmake -S . -B build -G "Visual Studio 17 2022" -A x64
cmake --build build --config Release --parallel
ctest --test-dir build -C Release --output-on-failure
cmake --install build --config Release --component plugin --prefix dist
```

The plugin folder is `build/plugin/tongs/` (`plugin.toml`, `symbols.toml`,
`settings.toml`, `translations/`, `tongs.dll`). `ctest` includes `anvil check plugin`,
which fails when `plugin/symbols.lock` does not match `plugin/symbols.toml`. After a
change of the symbols, verify them against the game and rewrite the lock:

```powershell
cmake -S . -B build -DEU4_EXE="C:/Program Files (x86)/Steam/steamapps/common/Europa Universalis IV/eu4.exe"
cmake --build build --config Release --target tongs-check
```

`tests/checks/` holds live checks: a set file and its drivers, which play a loaded game
through the pipe and fail when the game did not do what a command asked.
`input-settle.toml` is the one to play after a change to how input commands wait. Its
header has the command; it needs the team's check runner (hidden game starts on a private
profile), so CI does not run it.
