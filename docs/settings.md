# Tongs settings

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
`TONGS_INSTANCE=guest` or `--instance guest`; see [design.md](design.md),
"Several games on one computer". [docs/two-games.md](two-games.md) sets up two games
(a GOG and a Steam copy) with the same playset and settings for one multiplayer game, on
Linux and Windows.

The Anvil panel and Anvil Manager show these settings and Tongs' description in French,
German, Spanish, Simplified and Traditional Chinese, Japanese, Korean or Polish, from
[`plugin/translations/`](../plugin/translations/). The translations are drafts that native
speakers have not checked yet; corrections are welcome in an issue or a pull request.
