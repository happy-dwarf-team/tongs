# Tongs safety and limitations

What Tongs may do to a running game, who can reach it, and where it stops. The switches are in [settings.md](settings.md).

## Safety

- **Off by default.** The pipe opens only with `enabled = true` in
  `anvil/data/tongs/settings.toml`. Keyboard, mouse and navigation (camera and province
  views) also need `input = true`, and console commands need the **Game calls** module
  (see [Settings](settings.md)).
- **Local only.** Only clients of the Windows user running the game can connect (pipe
  DACL, remote clients rejected). There is no network listener, except under Wine with
  `bridge = true`: then also a socket on `127.0.0.1` that needs a token and a client of
  the same Linux user ([the design](design.md#the-socket-under-wine)). The Python
  client and the MCP server refuse a pipe that another Windows user created under this
  name.
- **Game text is data.** Text from the game and its mods reaches a client as it is. An
  agent should treat it as data, not instructions; the MCP server says so in its
  instructions.
- **Game calls change game state.** `console` runs the game's own console commands.
  Tongs refuses some commands always and others unless allowed
  ([Console](commands.md#console)), refuses every game call in ironman and
  multiplayer by default, and logs and counts every game call and refusal (`game_calls`,
  `game_calls_total`) with the command, the pipe instance and the game date, so a
  measurement can reject the run. Decisions: [ADR 0001](adr/0001-game-calls-in-tongs.md).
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

## Ironman and multiplayer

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
