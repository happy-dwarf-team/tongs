"""Check driver: the game has taken every key, text and mouse command by the time Tongs answers it
(tests/checks/input-settle.toml). A live check, not a unit test: it presses keys and clicks in a loaded game.

    input_settle.py frames|fixed

`frames` expects the settle by frames (`settled_frames` in the answers), `fixed` the fixed wait of
`frame_settle = false` (no such member). Every input is followed by its proof: the state in the command's own
answer where the state shows it (the pause, the map mode, the speed), else the very next read (`cursor`,
`selection`, `ui find`). A step the game has not taken by then fails the check, and the driver then looks for
the effect for 2 s more, to say how late it came (`late_ms`). One effect is late in the game itself: a province's
view closes about 0.3 s after `key escape` with either wait, so that step passes when the view closes in that time.

It also writes the game window as a PNG whole, by `scale=`, by `max_width=` and as a scaled region, and copies the
files into the run folder.

driver.json: `steps` (every input with its time, `settled_frames` and proof), `groups` (per kind: how many were
taken, how late the others were shown, the median and the longest time, the frames counted) and `screenshots`.

It runs under the lab's check runner, which gives the run through the environment (LAB_REPO, LAB_RUN_DIR, ...).
"""
import os
import pathlib
import shutil
import statistics
import sys
import time

sys.path.insert(0, str(pathlib.Path(os.environ["LAB_REPO"]) / "scripts"))
import check_driver  # noqa: E402

MODE = sys.argv[1] if len(sys.argv) > 1 else "frames"
PROVINCES_WANTED = 3
LATE_LIMIT_S = 2.0  # how long a missing effect is looked for after the answer


class Steps:
    """Sends inputs and keeps, for each, what the answer said and whether the game had taken it."""

    def __init__(self, check, game):
        self.check = check
        self.game = game
        self.steps = []

    def send(self, group, command):
        started = time.monotonic()
        answer = self.game.call(command)
        step = {"group": group, "request": command, "ok": bool(answer.get("ok")),
                "ms": round((time.monotonic() - started) * 1000, 1), "waited_ms": answer.get("waited_ms"),
                "settled_frames": answer.get("settled_frames"), "taken": None, "proof": None}
        if "hover_attempts" in answer:
            step["hover_attempts"] = answer["hover_attempts"]
        self.answered = time.monotonic()
        self.steps.append(step)
        self.check.expect(step["ok"], f"{command}: {answer.get('error')}")
        if step["ok"]:
            if MODE == "frames":
                self.check.expect(step["settled_frames"] is not None, f"{command}: no settled_frames in the answer")
            else:
                self.check.expect(step["settled_frames"] is None, f"{command}: settled_frames with the fixed wait")
        return answer, step

    def prove(self, step, taken, proof, again=None, slow=False):
        """`taken`: the first read after the answer showed the input's effect. When it did not, `again` (a read
        that answers whether it shows now) is asked for up to LATE_LIMIT_S, and `late_ms` is when it first did.
        `slow`: an effect the game itself shows late (a view that closes), so showing it within the limit passes."""
        step["taken"] = bool(taken)
        step["proof"] = proof
        if not taken and again is not None:
            step["late_ms"] = None
            while time.monotonic() - self.answered < LATE_LIMIT_S:
                if again():
                    step["late_ms"] = round((time.monotonic() - self.answered) * 1000, 1)
                    break
                time.sleep(0.005)
            late = f"; shown {step['late_ms']} ms after the answer" if step["late_ms"] is not None else "; never shown"
            step["proof"] = proof = proof + late
        shown = taken or (slow and step.get("late_ms") is not None)
        self.check.expect(shown, f"{step['request']}: not taken ({proof})")
        return bool(shown)

    def groups(self):
        out = {}
        for step in self.steps:
            g = out.setdefault(step["group"], {"inputs": 0, "proven": 0, "taken": 0, "late_ms": [], "ms": [], "frames": {}})
            g["inputs"] += 1
            g["ms"].append(step["ms"])
            if step["taken"] is not None:
                g["proven"] += 1
                g["taken"] += step["taken"]
            if "late_ms" in step:
                g["late_ms"].append(step["late_ms"])
            if step["settled_frames"] is not None:
                key = str(step["settled_frames"])
                g["frames"][key] = g["frames"].get(key, 0) + 1
        for g in out.values():
            times = g.pop("ms")
            g["median_ms"] = round(statistics.median(times), 1)
            g["max_ms"] = max(times)
        return out


def pause_key(check, s):
    """`key space` flips the pause: the answer's own `paused` says so."""
    paused = s.game.call("speed 1", check=True)["paused"]  # speed 1: few hours pass while the pause is off
    check.expect(paused, "the game is paused before the pause key")
    for _ in range(6):
        answer, step = s.send("key: pause", "key space")
        s.prove(step, answer.get("paused") == (not paused), f"paused {paused} -> {answer.get('paused')} in the answer")
        paused = answer.get("paused")
    if not paused:
        s.game.call("pause", check=True)


def map_mode_keys(check, s):
    """The map mode shortcuts: the answer's own `map_mode` changes with every key."""
    shown = s.game.call("key w").get("map_mode")  # not counted: the mode may be shown already
    seen = {}
    for key in ("q", "e", "r", "w", "q", "e", "r", "w"):
        answer, step = s.send("key: map mode", f"key {key}")
        mode = answer.get("map_mode")
        same_as_before = seen.setdefault(key, mode) == mode
        s.prove(step, mode != shown and same_as_before, f"map_mode {shown} -> {mode} in the answer")
        shown = mode
    check.set("map_modes", seen)


def speed_buttons(check, s):
    """`ui click` on the speed buttons: the answer's own `speed` moves by one."""
    speed = s.game.state()["speed"]
    for button, step_by in (("button_speedup", 1), ("button_speedup", 1), ("button_speeddown", -1), ("button_speeddown", -1)):
        answer, step = s.send("ui click", f"ui click speed_controls/{button}")
        s.prove(step, answer.get("speed") == speed + step_by, f"speed {speed} -> {answer.get('speed')} in the answer")
        speed = answer.get("speed")


def pointer(check, s, cx, cy):
    """`move`: the next `cursor` has the pointer there."""
    for dx, dy in ((0, 0), (-200, -120), (180, 90), (-60, 150), (0, 0)):
        x, y = cx + dx, cy + dy
        _, step = s.send("move", f"move {x} {y}")
        c = s.game.call("cursor")
        s.prove(step, c.get("point") == {"x": x, "y": y} and c.get("pointer") == "tongs",
                f"cursor: point {c.get('point')}, pointer {c.get('pointer')}")


def province_clicks(check, s, cx, cy):
    """`click` on the map opens the province's view: the next `selection` says so. `key escape` closes it, which
    the game shows about 0.3 s later with either wait, so that one is looked for (`slow`)."""
    tag = s.game.player()["tag"]
    country = s.game.country(tag)
    candidates = [p for p in [country.get("capital"), *country.get("provinces", [])] if p][:16]
    done = 0
    for province in dict.fromkeys(candidates):
        if done == PROVINCES_WANTED:
            break
        s.game.goto_province(province)
        c = s.game.call("cursor")
        under = c.get("province") or {}
        if not c.get("over_map") or under.get("id") != province or c.get("unit"):
            continue  # a widget or a unit is under the middle of the window: a click would go elsewhere
        _, step = s.send("click", f"click {cx} {cy}")
        view = s.game.selection()["view"]
        shows = lambda v: v.get("visible") and v.get("province") == province  # noqa: E731
        s.prove(step, shows(view), f"selection: view of {view.get('province')}, visible {view.get('visible')}; clicked {province}",
                again=lambda: shows(s.game.selection()["view"]))
        if shows(s.game.selection()["view"]):
            _, step = s.send("key: escape", "key escape")
            view = s.game.selection()["view"]
            s.prove(step, not view.get("visible"), f"selection: view visible {view.get('visible')}",
                    again=lambda: not s.game.selection()["view"].get("visible"), slow=True)
        done += 1
    check.set("provinces_clicked", done)
    check.expect(done == PROVINCES_WANTED, f"only {done} of {PROVINCES_WANTED} provinces had the map under the pointer")


def console_field(s):
    matches = s.game.call("ui find //console_edit all").get("matches", [])
    visible = [m for m in matches if m.get("visible")]
    return visible[0] if visible else None


def console_text(check, s):
    """`text` and `key backspace` in the console's field: the next `ui find` reads the field's text.
    Nothing is entered: the field is emptied again and the console closed."""
    _, step = s.send("key: console", "key grave")
    field = console_field(s)
    if not s.prove(step, field is not None, f"ui find console_edit: {'visible' if field else 'not visible'}",
                   again=lambda: console_field(s) is not None):
        field = console_field(s)
        if field is None:
            return
    text = field.get("text", "")
    for part in ("abc", "xyz"):
        _, step = s.send("text", f"text {part}")
        field = console_field(s) or {}
        s.prove(step, field.get("text") == text + part, f"console_edit {text!r} -> {field.get('text')!r}")
        text = field.get("text", text)
    while text:
        _, step = s.send("key: backspace", "key backspace")
        field = console_field(s) or {}
        if not s.prove(step, field.get("text") == text[:-1], f"console_edit {text!r} -> {field.get('text')!r}"):
            break
        text = field.get("text", "")
    _, step = s.send("key: console", "key grave")
    closed = console_field(s) is None
    s.prove(step, closed, f"ui find console_edit: {'closed' if closed else 'still visible'}",
            again=lambda: console_field(s) is None)


def wheel(s, cx, cy):
    """`scroll` over the map. No read answers the camera's height, so these are sent and timed only."""
    for steps in (-2, 2):
        s.send("scroll", f"scroll {steps} {cx} {cy}")


def screenshots(check, game, width, height):
    """The window whole, by `scale=`, by `max_width=`, and a region scaled; copies of the files in the run folder."""
    half = lambda side: max(1, (side * 50 + 50) // 100)  # noqa: E731
    region = (max(0, width // 2 - 400), max(0, height // 2 - 300), min(800, width), min(600, height))
    capped = min(1280, width)
    cases = [
        ("settle-full", "", (width, height), None),
        ("settle-half", "scale=50", (half(width), half(height)), (width, height)),
        ("settle-w1280", "max_width=1280", (capped, max(1, (height * capped + width // 2) // width)),
         (width, height) if capped < width else None),
        ("settle-region-half", "region={},{},{},{} scale=50".format(*region), (half(region[2]), half(region[3])),
         (region[2], region[3])),
    ]
    out = []
    for name, arguments, size, scaled_from in cases:
        command = f"screenshot {name} {arguments}".strip()
        started = time.monotonic()
        answer = game.call(command)
        ms = round((time.monotonic() - started) * 1000, 1)
        record = {"request": command, "ok": bool(answer.get("ok")), "ms": ms, "width": answer.get("width"),
                  "height": answer.get("height"), "bytes": answer.get("bytes"), "blank": answer.get("blank"),
                  "scaled_from": answer.get("scaled_from"), "method": answer.get("method")}
        out.append(record)
        if not check.expect(record["ok"], f"{command}: {answer.get('error')}"):
            continue
        check.expect((record["width"], record["height"]) == size, f"{command}: {record['width']}x{record['height']}, not {size}")
        expected = {"width": scaled_from[0], "height": scaled_from[1]} if scaled_from else None
        check.expect(record["scaled_from"] == expected, f"{command}: scaled_from {record['scaled_from']}, not {expected}")
        check.expect(record["blank"] is False, f"{command}: a blank picture")
        shutil.copy2(answer["path"], check.run_dir / pathlib.Path(answer["path"]).name)
    check.set("screenshots", out)


def body(check):
    check.set("mode", MODE)
    check.ready()
    with check.game() as game:
        window = game.call("window", check=True)
        width, height = window["width"], window["height"]
        cx, cy = width // 2, height // 2
        check.set("window", {"width": width, "height": height})
        s = Steps(check, game)
        try:
            with check.phase("inputs"):
                pause_key(check, s)
                map_mode_keys(check, s)
                speed_buttons(check, s)
                pointer(check, s, cx, cy)
                province_clicks(check, s, cx, cy)
                console_text(check, s)
                wheel(s, cx, cy)
        finally:
            check.set("steps", s.steps)
            check.set("groups", s.groups())
            proven = [step for step in s.steps if step["taken"] is not None]
            check.set("inputs", len(s.steps))
            check.set("proven", len(proven))
            check.set("taken", sum(step["taken"] for step in proven))
        with check.phase("screenshots"):
            screenshots(check, game, width, height)
        game.call("release")
        check.expect(game.state().get("paused"), "the game is paused at the end")


check_driver.main(body)
