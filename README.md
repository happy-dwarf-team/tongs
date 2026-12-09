# Tongs

[![build](https://github.com/happy-dwarf-team/tongs/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/happy-dwarf-team/tongs/actions/workflows/build.yml)
[![Latest release](https://img.shields.io/github/v/release/happy-dwarf-team/tongs)](https://github.com/happy-dwarf-team/tongs/releases/latest)
[![Steam Workshop](https://img.shields.io/badge/Steam%20Workshop-Tongs-1b2838?logo=steam)](https://steamcommunity.com/sharedfiles/filedetails/?id=3826695093)
[![License: MIT](https://img.shields.io/github/license/happy-dwarf-team/tongs)](LICENSE)

**Control Europa Universalis IV from scripts and agents.** Tongs is an
[Anvil](https://github.com/happy-dwarf-team/anvil) plugin: test scripts and AI agents talk to
a running game through a local named pipe instead of reading pixels from screenshots.

**Install guide, commands and settings: [anvil.happydwarf.dev/plugins/tongs](https://anvil.happydwarf.dev/plugins/tongs/).**

Everything is off until you turn it on. The pipe opens only with `enabled = true`, the keyboard
and mouse need `input = true`, and console commands and save loads, the only way Tongs changes
game state, need the **Game calls** module. Only programs of the Windows user running the game
can connect, and there is no network listener (except an opt-in loopback socket under Wine).
Details: [Safety](https://anvil.happydwarf.dev/plugins/tongs/#safety).

## What it can do

| What | Example commands | Needs |
| --- | --- | --- |
| Read the game | `state`, `window`, `threads`, `frames`, `screenshot` | `enabled` |
| Read the interface | `ui find`, `ui tree`, `event list` | `enabled` |
| Read the world | `province`, `country`, `units`, `cursor` | `enabled` |
| Wait and listen | `wait_until`, `cancel`, `subscribe` | `enabled` |
| Keyboard and mouse | `pause`, `speed`, `run_until`, `key`, `click`, `ui click`, `event choose` | `input` |
| Camera and views | `province open`, `province goto`, `map_mode` | `input` |
| Game calls (change game state) | `console`, `save load` | the Game calls module |

Every command and its answer: [docs/commands.md](docs/commands.md). The clients (PowerShell,
Python, MCP) and the services for other plugins: [docs/clients.md](docs/clients.md).

## Requirements

- EU4 1.37.5 (Steam, Windows 64-bit) or 1.37.5.2 or 1.37.5.0 (GOG, Windows 64-bit). Anvil
  skips Tongs on other builds.
- Anvil 1.23 or newer with its standard plugin `anvil-game`, which comes with Anvil.

## Install

1. [Install Anvil](https://anvil.happydwarf.dev/docs/install/), then
   [install the plugin](https://anvil.happydwarf.dev/docs/install-plugins/): **Install** on the
   **Catalog** page of Anvil Manager, the
   [Steam Workshop mod](https://steamcommunity.com/sharedfiles/filedetails/?id=3826695093), or
   `tongs-windows-x64.zip` from the [latest release](https://github.com/happy-dwarf-team/tongs/releases/latest)
   extracted into `<EU4>/anvil/plugins/`.
2. Turn it on on the Manager's **Plugins** page or in `anvil/data/tongs/settings.toml`:
   `enabled = true`, and `input = true` for the keyboard, mouse and camera.
3. Start the game and load a save.

To uninstall, click **Remove** on the Manager's **Plugins** page, or delete the `tongs` folder.

## Quick start

```powershell
.\scripts\tongs.ps1 state
# {"ok":true,"in_game":true,"date":"1719.3.17","speed":2,"paused":true,...}
.\scripts\tongs.ps1 'run_until 1719.6.1 speed=5' screenshot
```

For agents such as Claude Code, add the MCP server in [`mcp/`](mcp/README.md):

```powershell
claude mcp add --transport stdio tongs -- uv run --frozen --directory C:\path\to\tongs\mcp tongs-mcp
```

## Settings

All off but the command journal and `frame_settle`, which only decides how long an input command
waits before it answers. Your values go into `anvil/data/tongs/settings.toml`:

```toml
enabled = true      # open the pipe
input = true        # keyboard, mouse and navigation commands
```

Console commands and save loads are the **Game calls** module: turn it on under Tongs in Anvil
Manager, or with `enabled_modules = ["tongs.game_calls"]` in `anvil/anvil.toml`. Every setting,
environment overrides and several games on one computer: [Settings](https://anvil.happydwarf.dev/plugins/tongs/#settings).

## Limitations

- **Ironman and multiplayer suspend Tongs** unless you allow it there; game calls need their own
  opt-in ([details](https://anvil.happydwarf.dev/plugins/tongs/#multiplayer-and-ironman)).
- `save load` loads an ironman save only from an ironman game that allows game calls.
- The translations of the settings are drafts that native speakers have not checked yet.

## Help

Ask in the `#help-and-bugs` forum on the team's [Discord server](https://discord.happydwarf.dev/)
(English; Tongs tag). Report bugs in an [issue](https://github.com/happy-dwarf-team/tongs/issues/new/choose)
with `anvil/anvil.log` of that start and the commands sent, and security problems as
[SECURITY.md](SECURITY.md) says.

## Building

```powershell
cmake -S . -B build -G "Visual Studio 17 2022" -A x64
cmake --build build --config Release --parallel
ctest --test-dir build -C Release --output-on-failure
```

You need Visual Studio 2022 (or Build Tools) with the C++ workload, CMake 3.25 or newer and Git.
[CONTRIBUTING.md](CONTRIBUTING.md) covers the SDK, the symbols check and releases;
[docs/design.md](docs/design.md) the design and addresses; [docs/workshop.md](docs/workshop.md)
the Workshop mod.

## License

MIT, see [LICENSE](LICENSE). Tongs is an unofficial community project, not affiliated with or
endorsed by Paradox Interactive.
