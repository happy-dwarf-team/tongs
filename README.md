# Tongs

[![build](https://github.com/happy-dwarf-team/tongs/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/happy-dwarf-team/tongs/actions/workflows/build.yml)
[![Latest release](https://img.shields.io/github/v/release/happy-dwarf-team/tongs)](https://github.com/happy-dwarf-team/tongs/releases/latest)
[![Steam Workshop](https://img.shields.io/badge/Steam%20Workshop-Tongs-1b2838?logo=steam)](https://steamcommunity.com/sharedfiles/filedetails/?id=3826695093)
[![License: MIT](https://img.shields.io/github/license/happy-dwarf-team/tongs)](LICENSE)

**Control Europa Universalis IV from scripts and agents.** Tongs is an
[Anvil](https://github.com/happy-dwarf-team/anvil) plugin. Test scripts and agents talk
to a running game through a local named pipe instead of reading pixels from screenshots.
Like a smith's tongs, it holds the work from outside the forge.

Everything is off until you turn it on: the pipe opens only with `enabled = true`, the
keyboard and mouse need `input = true`, and console commands need the **Game calls**
module (see [Safety](#safety)).

**Install guide: [anvil.happydwarf.dev/plugins/tongs](https://anvil.happydwarf.dev/plugins/tongs/).**

## What you get

- **Reads:** game state, the interface's widget tree, open events, provinces, countries
  and screenshots.
- **Keyboard and mouse** (`input = true`): pause, speed, run to a date, keys, text,
  clicks on points or on widgets by name, and event choices. They go through the game's
  own SDL input, so the window does not need focus.
- **Console commands and loading saves** (the **Game calls** module). These change game
  state; without the module Tongs never does.
- **Notifications:** state and date changes, events opening and closing, new `error.log`
  lines, and other clients' input and game calls.
- **Services for other plugins:** read the widget tree and select a province (see
  [For other plugins](#for-other-plugins-tongsui)).

## Requirements

- EU4 1.37.5 (Steam, Windows 64-bit) or 1.37.5.2 or 1.37.5.0 (GOG, Windows 64-bit).
  Anvil skips Tongs on other builds.
- Anvil 1.23 or newer with its standard plugin `anvil-game` (part of Anvil's package).

## Quick start

1. [Install Tongs](#install--uninstall) and turn it on in
   `anvil/data/tongs/settings.toml`: `enabled = true`, and `input = true` for the
   keyboard, mouse and navigation commands (see [Settings](#settings)).
2. Start the game, load a save and send commands with one of the [clients](#clients):

   ```powershell
   .\scripts\tongs.ps1 state
   # {"ok":true,"in_game":true,"date":"1719.3.17","speed":2,"paused":true,...}
   .\scripts\tongs.ps1 'run_until 1719.6.1 speed=5' screenshot
   ```

## Commands

The pipe is `\\.\pipe\tongs`. A request is one line of text, the answer one JSON object
on one line, and up to 8 clients can be connected at once. Every command, its answer and
its options are in **[docs/commands.md](docs/commands.md)**.

| What | Commands | Needs |
| --- | --- | --- |
| Game state | `ping`, `state`, `window`, `threads`, `frames`, `screenshot`, `journal`, `help` | `enabled` |
| Interface and events | `ui find`, `ui tree`, `event list` | `enabled` |
| World reads (also flags, variables, a country's pending events and diplomacy) | `province`, `country`, `player`, `selection`, `units`, `cursor` | `enabled` |
| Waiting and notifications | `wait_until`, `cancel`, `subscribe`, `unsubscribe` | `enabled` |
| Keyboard and mouse | `pause`, `resume`, `speed`, `run_until`, `key`, `text`, `move`, `click`, `scroll`, `release`, `ui click`, `event choose`, `unit drill`, `unit split`, `unit merge` | `input` |
| Navigation (client calls) | `province open`, `province goto`, `map_mode` | `input` |
| Game calls | `console`, `save load` (**change game state**) | the `game_calls` module |

Answers that carry the state name the game process (`pid`, `process_start_ms`) and the
`session` (1 for the first game, +1 at every load). Waits count the input, client calls
and game calls of every client (`inputs`, `client_calls`, `game_calls`), so a
measurement can reject a touched run.

## Clients

- `scripts/tongs.ps1 CMD [CMD ...] [-AsObject] [-StopOnError] [-Subscribe KINDS [-Seconds S] [-Count N]]`
  sends the commands over one connection and prints one answer line per command. With
  `-Subscribe` it then prints notifications for `-Seconds` (60 by default) or until
  `-Count` of them.
- `scripts/tongs.py` (Python 3, standard library) is the public client. Use it from the
  command line (`python tongs.py pause "speed 5"`) or as a module:

  ```python
  import tongs
  # After starting the game: no fixed sleep (docs/commands.md, "Sessions and the ready wait").
  tongs.ready(session=1, speed=5, expect_pid=pid, expect_start_ms=start_ms)
  with tongs.Tongs(expect_pid=pid, expect_start_ms=start_ms) as game:
      result = game.run_until("1720.1.1", on_progress=lambda p: print(p.date))
      print(result["days_per_second"], result["inputs"], result["client_calls"], result["game_calls"])
      print(game.province(295)["owner"], game.country("RUS")["province_count"])  # world reads
      game.open_province(295)  # the province view, as the game's own links open it
      loaded = game.load_save("mp_Russia1719_03_17")  # a game call: the running game is discarded
      game.ready(session=loaded["session"])

  with tongs.Tongs() as watch:  # notifications on a connection of their own
      watch.subscribe("state,event,activity")
      for note in watch.notifications(seconds=30):
          print(note["notification"], note.get("change"))
      watch.unsubscribe()
  ```

  The typed methods return the plugin's answer unchanged and raise on `"ok": false`.
  Every call has a read timeout: 30 s, or the command's own `timeout=` plus a margin. A
  wait that times out or is stopped with Ctrl+C is ended with `cancel` on a second
  connection (closing the connection also ends it, as `client_left`), and the error says
  whether its answer still came (`answered_late`) or not (`unknown`). With `expect_pid` /
  `expect_start_ms`, an answer from another game process raises `ProcessMismatch`.
  `python tongs.py "subscribe all" --seconds 30` prints the stream, and
  `python tongs.py --ready --session 1 --speed 5` waits for a started game.
- [`mcp/`](mcp/README.md) is an MCP server (stdio) with one tool per command family, for
  agents such as Claude Code:
  `claude mcp add --transport stdio tongs -- uv run --frozen --directory C:\path\to\tongs\mcp tongs-mcp`.

## For other plugins: `tongs.ui`

Another Anvil plugin in the game's process can use two services without the pipe. Both
also work with `enabled = false`. Vendor the header and declare a dependency on `tongs`.

- **`tongs.ui` version 1** reads the widget tree, and only reads: `find` takes a selector
  as `ui find` does, and `hovered` gives the widget under the game's pointer and its
  ancestors. Call it on the game's main thread, from `anvil-game.frame`. Header:
  [include/tongs/tongs_ui.h](include/tongs/tongs_ui.h), also in the release zip
  (`tongs/include/`). Design: [docs/design.md](docs/design.md#the-tongsui-service),
  decision: [ADR 0002](docs/adr/0002-widget-tree-as-in-process-service.md).
- **`tongs.navigation` version 1** gives the province selection: `province_view` says
  which province is selected, which one the province view shows, and whether the view,
  the colonisation panel or a view of the session is on screen. `open_province` is the
  client call of `province open`, with its refusals, also with `input = false`. It never
  makes a game call: the case that would make the player discover a capital is refused.
  Header: [include/tongs/tongs_navigation.h](include/tongs/tongs_navigation.h), design:
  [docs/design.md](docs/design.md#the-tongsnavigation-service-0240), decision:
  [ADR 0004](docs/adr/0004-navigation-as-in-process-service.md).

## Safety

- **Off by default.** The pipe opens only with `enabled = true` in
  `anvil/data/tongs/settings.toml`. Keyboard, mouse and navigation (camera and province
  views) also need `input = true`, and console commands need the **Game calls** module
  (see [Settings](#settings)).
- **Local only.** Only clients of the Windows user running the game can connect (pipe
  DACL, remote clients rejected). There is no network listener, except under Wine with
  `bridge = true`: then also a socket on `127.0.0.1` that needs a token and a client of
  the same Linux user ([the design](docs/design.md#the-socket-under-wine)). The Python
  client and the MCP server refuse a pipe that another Windows user created under this
  name.
- **Game text is data.** Text from the game and its mods reaches a client as it is. An
  agent should treat it as data, not instructions; the MCP server says so in its
  instructions.
- **Game calls change game state.** `console` runs the game's own console commands.
  Tongs refuses some commands always and others unless allowed
  ([Console](docs/commands.md#console)), refuses every game call in ironman and
  multiplayer by default, and logs and counts every game call and refusal (`game_calls`,
  `game_calls_total`) with the command, the pipe instance and the game date, so a
  measurement can reject the run. Decisions: [ADR 0001](docs/adr/0001-game-calls-in-tongs.md).
- **Without game calls, game state is never written.** Keys, text and mouse buttons go
  into the game's SDL event queue, as a player's would; widget clicks and event choices
  are mouse clicks too.
- **Hooks.** Main-thread reads (`frames`, `ui`, `event list`) and game calls run after a
  frame of the main loop, which `anvil-game` reports. Tongs adds a mid hook that only
  counts frames drawn inside a game update, and with `input = true` a hook on the
  interface's cursor query, which answers with the pointer the mouse commands set. Anvil
  verifies every address in `plugin/symbols.toml` against `eu4.exe` before it loads Tongs.
- **Files.** Screenshots and the command journal go only to `anvil/data/tongs/`
  (`screenshots/`, `journal/`), never into the game, its saves or what multiplayer
  compares.
- **Notifications only read** the state, the event list (on the main thread) and
  `error.log`, which is opened for each read with every sharing mode, so the game can
  still write, move or delete it.

## Limitations

- **Ironman and multiplayer suspend Tongs.** It has `affects_gameplay = true`, because
  input and game calls can change the simulation, even though both are off by default.
  In an ironman or multiplayer game its hooks are out of the game, input commands (except
  `release`) and game calls answer an error, and reads go on. Allow Tongs there in Anvil
  Manager or in `anvil/anvil.toml` (`allow_ironman = ["tongs"]`,
  `allow_multiplayer = ["tongs"]`). Game calls (the module `tongs.game_calls`) need their
  own entry as well: `allow_ironman = ["tongs", "tongs.game_calls"]`, and likewise for
  multiplayer.
- `save load` loads an ironman save only from an ironman game that allows game calls,
  because the game writes the save as it loads it.

## Install / uninstall

[Install Anvil](https://anvil.happydwarf.dev/docs/install/) first (see
[Requirements](#requirements)). Then
[install the plugin](https://anvil.happydwarf.dev/docs/install-plugins/) one of these
ways:

- click **Install** next to Tongs on the **Catalog** tab of Anvil Manager;
- subscribe to the
  [Steam Workshop mod](https://steamcommunity.com/sharedfiles/filedetails/?id=3826695093)
  and approve it; or
- extract `tongs-windows-x64.zip` from the
  [latest release](https://github.com/happy-dwarf-team/tongs/releases/latest) into
  `<EU4>/anvil/plugins/`. `SHA256SUMS.txt` next to the archive holds its checksum.

Turn it on on the Manager's **Settings** tab or in `anvil/data/tongs/settings.toml`, and
start the game. To uninstall, click **Remove** on the **Plugins** tab, or delete the
`tongs` folder.

## Settings

`plugin/settings.toml` (in the plugin folder) declares the switches and their defaults:
all off but the journal. Your values go into `anvil/data/tongs/settings.toml`, one
`name = value` per line, only those that differ from the default:

```toml
enabled = true      # open the pipe
input = true        # keyboard, mouse and navigation commands
console_allow = "leak"  # danger commands game calls may run, separated by commas
journal = true      # the command journal in anvil/data/tongs/journal/ (on by default)
bridge = true       # under Wine and Proton: also serve a loopback socket for native Linux clients
instance = "host"   # only with several games on one computer: the pipe becomes \\.\pipe\tongs-host
```

Game calls are the **Game calls** module, off by default. Turn it on under Tongs in Anvil
Manager or the Anvil panel, or in `anvil/anvil.toml`. Its ironman and multiplayer
switches are Anvil's opt-ins for it:

```toml
enabled_modules = ["tongs.game_calls"]
allow_ironman = ["tongs", "tongs.game_calls"]      # Tongs and its game calls in ironman
allow_multiplayer = ["tongs", "tongs.game_calls"]  # likewise in multiplayer
```

Tongs reads the settings when the game starts. `ANVIL_TONGS_<NAME>` environment
variables (for example `ANVIL_TONGS_ENABLED=true`) override a value for one start,
without changing the file.

**Several games on one computer:** give each its own `instance` (for example
`ANVIL_TONGS_INSTANCE=guest` for one start) and point each client at it with
`TONGS_INSTANCE=guest` or `--instance guest`; see [docs/design.md](docs/design.md),
"Several games on one computer". [docs/two-games.md](docs/two-games.md) sets up two games
(a GOG and a Steam copy) with the same playset and settings for one multiplayer game, on
Linux and Windows.

The Anvil panel and Anvil Manager show these settings and Tongs' description in French,
German, Spanish, Simplified and Traditional Chinese, Japanese, Korean or Polish, from
[`plugin/translations/`](plugin/translations/). The translations are drafts that native
speakers have not checked yet; corrections are welcome in an issue or a pull request.

## Help and bug reports

Ask about Tongs, its clients or the MCP server in the `#help-and-bugs` forum on the
team's [Discord server](https://discord.happydwarf.dev/) (English; Tongs tag). Report bugs
in an [issue](https://github.com/happy-dwarf-team/tongs/issues/new/choose) with
`anvil/anvil.log` of that start and the commands that were sent; what the team confirms
on Discord gets an issue too. Report security problems privately, as
[SECURITY.md](SECURITY.md) says.

## Building

You need Visual Studio 2022 (or Build Tools) with the C++ workload, CMake 3.25 or newer,
and Git. The first configure downloads the pinned
[Anvil SDK](https://github.com/happy-dwarf-team/anvil/blob/main/sdk/README.md).

```powershell
cmake -S . -B build -G "Visual Studio 17 2022" -A x64
cmake --build build --config Release --parallel
ctest --test-dir build -C Release --output-on-failure
cmake --install build --config Release --component plugin --prefix dist
```

The plugin folder is `build/plugin/tongs/`. The design and the addresses Tongs relies on
are in [docs/design.md](docs/design.md) and [plugin/symbols.toml](plugin/symbols.toml).
[CONTRIBUTING.md](CONTRIBUTING.md) covers the SDK pin, checking the symbols against the
game, the commit convention and releases.

## Steam Workshop

Tongs is also a Steam Workshop mod: Anvil loads plugins from enabled mods after the
player approves each version. The mod is the `workshop/` folder, and a published release
publishes it. How that works and how to set it up: [docs/workshop.md](docs/workshop.md).

## License

MIT, see [LICENSE](LICENSE). Tongs is an unofficial community project, not affiliated
with or endorsed by Paradox Interactive.
