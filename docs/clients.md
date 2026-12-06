# Tongs clients

For people who write scripts, agents or plugins that talk to Tongs. Every command and its answer
are in [commands.md](commands.md). Settings, safety and limits are on the
[Tongs page](https://anvil.happydwarf.dev/plugins/tongs/).

| Client | Use it for | Where |
| --- | --- | --- |
| `tongs.ps1` | A few commands from PowerShell | [`scripts/tongs.ps1`](../scripts/tongs.ps1) |
| `tongs.py` | Scripts and tests in Python 3 (standard library only) | [`scripts/tongs.py`](../scripts/tongs.py) |
| MCP server | Agents such as Claude Code | [`mcp/`](../mcp/README.md) |
| `tongs.ui`, `tongs.navigation` | Another Anvil plugin in the game's process | [For other plugins](#for-other-plugins) |

## PowerShell: tongs.ps1

```text
scripts/tongs.ps1 CMD [CMD ...] [-AsObject] [-StopOnError] [-Subscribe KINDS [-Seconds S] [-Count N]]
```

- Sends the commands over one connection and prints one answer line per command.
- `-Subscribe KINDS` then prints notifications until `-Seconds` pass (60 by default) or `-Count`
  of them have come.

## Python: tongs.py

From the command line:

```powershell
python tongs.py pause "speed 5"                   # commands, one answer line each
python tongs.py "subscribe all" --seconds 30      # print the notification stream
python tongs.py --ready --session 1 --speed 5     # wait until a started game takes input
```

As a module:

```python
import tongs
# After starting the game: wait for it instead of a fixed sleep
# (commands.md, "Sessions and the ready wait").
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

What the module does for you:

- **Answers:** the typed methods return the plugin's answer unchanged and raise on `"ok": false`.
- **Timeouts:** every call has a read timeout of 30 s, or the command's own `timeout=` plus a
  margin.
- **Stopped waits:** a wait that times out or is stopped with Ctrl+C is ended with `cancel` on a
  second connection. The error says whether its answer still came (`answered_late`) or not
  (`unknown`). Closing the connection also ends a wait, as `client_left`.
- **The right game:** with `expect_pid` and `expect_start_ms`, an answer from another game process
  raises `ProcessMismatch`. To refuse a command after a load, add `expect_session=N` to its line
  (`game.call("pause expect_session=3")`); the answer is then `session_mismatch` (see
  [Pinning the session](commands.md#pinning-the-session-expect_session)).

## MCP server

[`mcp/`](../mcp/README.md) is an MCP server over stdio, with one tool per command family. Add it
to Claude Code with:

```powershell
claude mcp add --transport stdio tongs -- uv run --frozen --directory C:\path\to\tongs\mcp tongs-mcp
```

Its README lists the tools, their arguments and the timeouts of common clients.

## For other plugins

Another Anvil plugin in the game's process can use two services instead of the pipe:

- Both work with `enabled = false` too.
- Vendor the header and declare a dependency on `tongs`.

### tongs.ui (version 1): read the widget tree

- `find` takes a selector, as `ui find` does.
- `hovered` gives the widget under the game's pointer and its ancestors.
- It only reads. Call it on the game's main thread, from `anvil-game.frame`.

Header: [include/tongs/tongs_ui.h](../include/tongs/tongs_ui.h), also in the release zip
(`tongs/include/`). Design: [design.md](design.md#the-tongsui-service-0170). Decision:
[ADR 0002](adr/0002-widget-tree-as-in-process-service.md).

### tongs.navigation (version 1): the province selection

- `province_view` says which province is selected, which one the province view shows, and
  whether the view, the colonisation panel or a view of the session is on screen.
- `open_province` is the client call of `province open`, with its refusals. It works with
  `input = false` too.
- It never makes a game call: the case that would make the player discover a capital is
  refused.

Header: [include/tongs/tongs_navigation.h](../include/tongs/tongs_navigation.h). Design:
[design.md](design.md#the-tongsnavigation-service-0240). Decision:
[ADR 0004](adr/0004-navigation-as-in-process-service.md).
