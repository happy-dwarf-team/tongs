# Tongs clients

Programs that talk to Tongs: the PowerShell and Python clients and the MCP server over the pipe, and other Anvil plugins in the game's process. Every command and its answer are in [commands.md](commands.md).

## Over the pipe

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
- [`mcp/`](../mcp/README.md) is an MCP server (stdio) with one tool per command family, for
  agents such as Claude Code:
  `claude mcp add --transport stdio tongs -- uv run --frozen --directory C:\path\to\tongs\mcp tongs-mcp`.

## For other plugins

Another Anvil plugin in the game's process can use two services without the pipe. Both
also work with `enabled = false`. Vendor the header and declare a dependency on `tongs`.

- **`tongs.ui` version 1** reads the widget tree, and only reads: `find` takes a selector
  as `ui find` does, and `hovered` gives the widget under the game's pointer and its
  ancestors. Call it on the game's main thread, from `anvil-game.frame`. Header:
  [include/tongs/tongs_ui.h](../include/tongs/tongs_ui.h), also in the release zip
  (`tongs/include/`). Design: [design.md](design.md#the-tongsui-service-0170),
  decision: [ADR 0002](adr/0002-widget-tree-as-in-process-service.md).
- **`tongs.navigation` version 1** gives the province selection: `province_view` says
  which province is selected, which one the province view shows, and whether the view,
  the colonisation panel or a view of the session is on screen. `open_province` is the
  client call of `province open`, with its refusals, also with `input = false`. It never
  makes a game call: the case that would make the player discover a capital is refused.
  Header: [include/tongs/tongs_navigation.h](../include/tongs/tongs_navigation.h), design:
  [design.md](design.md#the-tongsnavigation-service-0240), decision:
  [ADR 0004](adr/0004-navigation-as-in-process-service.md).
