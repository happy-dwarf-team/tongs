"""Check driver: in an ironman game Anvil keeps Tongs suspended, the reads answer and everything else is refused
(tests/checks/suspended-reads.toml, #259). A live check, not a unit test; it changes nothing in the game.

The save is an ironman one and anvil.toml does not allow Tongs there. Every read must answer `ok` within READ_LIMIT_S;
every input, navigation and game call must answer that Anvil suspended Tongs; and the date, the pause, the speed and
the map mode must be the same before and after. The game writes an ironman save by itself as soon as it has loaded
it; the driver puts the save back, so that the check starts from the same game every time.

driver.json: `reads` and `refused` (each request with its time and what it answered), `before` and `after`.

It runs under the lab's check runner, which gives the run through the environment (LAB_REPO, LAB_RUN_DIR, ...).
"""
import os
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(os.environ["LAB_REPO"]) / "scripts"))
import check_driver  # noqa: E402

READ_LIMIT_S = 3.0  # a read waits for one frame; without frames it would wait 10 s and answer `main thread busy`
READS = ["state", "frames", "help", "player", "country RUS", "province 295", "units", "selection", "cursor",
         "event list", "ui find //*", "ui tree"]
REFUSED = ["key space", "text a", "move 5 5", "click 5 5", "scroll 1", "pause", "resume", "speed 3",
           "run_until 1800.1.1 timeout=1", "ui click //*", "event choose 1", "province open 295", "province goto 295",
           "map_mode political", "unit drill start 1", "unit split 1", "unit merge 1 2", "console echo x",
           "save load no-such-save"]
UNCHANGED = ["in_game", "date", "paused", "paused_flag", "speed", "map_mode", "session"]


def ready(check):
    """The save loaded; a notice that holds the load in the menu is clicked away, as a player would."""
    try:
        return check.ready()
    except check.tongs.ReadyError as error:
        if "blocked" not in str(error):
            raise
        check.set("notice", str(error)[:300])
        with check.game() as game:
            game.call("ui click DefaultConfirm/AgreeButton")
        return check.ready()


def ask(game, request):
    started = time.monotonic()
    answer = game.call(request)
    return answer, {"request": request, "ms": round((time.monotonic() - started) * 1000, 1), "ok": answer.get("ok"),
                    "error": answer.get("error")}


def body(check):
    # The driver starts with the process, long before the load.
    saves = {path: path.read_bytes() for path in (pathlib.Path(os.environ["LAB_USER_DIR"]) / "save games").glob("*.eu4")}
    ready(check)
    with check.game() as game:
        game.call("frames")  # `ironman` and `multiplayer` join `state` once the main thread has read the mode
        state = game.state()
        check.set("before", {key: state.get(key) for key in UNCHANGED + ["ironman"]})
        check.expect(state.get("ironman"), "the game is an ironman game")
        check.expect(game.call("help").get("suspended"), "Anvil keeps Tongs suspended")
        reads, refused = [], []
        for request in READS:
            _, row = ask(game, request)
            reads.append(row)
            check.expect(row["ok"] and row["ms"] < READ_LIMIT_S * 1000, f"read {request}: {row}")
        for request in REFUSED:
            answer, row = ask(game, request)
            refused.append(row)
            says = answer.get("error") == "suspended" or "Anvil suspended Tongs" in str(answer)
            check.expect(row["ok"] is False and says, f"{request} is refused as suspended: {row}")
        check.set("reads", reads)
        check.set("refused", refused)
        after = game.state()
        check.set("after", {key: after.get(key) for key in UNCHANGED + ["ironman"]})
        for key in UNCHANGED:
            check.expect(state.get(key) == after.get(key), f"{key} unchanged: {state.get(key)} -> {after.get(key)}")
    for path, data in saves.items():
        path.write_bytes(data)


check_driver.main(body)
