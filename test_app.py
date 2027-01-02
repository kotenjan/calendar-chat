import contextlib
import io
import json
import os

os.environ["EXTRA_CALENDAR"] = "shared@group.calendar.google.com"
from app import CALENDARS, COLORS, DELETE, HOLIDAYS, LIST, TOOLS, parse


def stream(is_error=False, tools=TOOLS):
    event = {"id": "e1", "summary": "Schůzka", "colorId": "10", "start": {"dateTime": "2027-01-24T08:00:00Z"}, "end": {"dateTime": "2027-01-24T09:00:00Z"}}
    call = lambda i, name: {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": i, "name": name, "input": {}}]}}
    answer = lambda i, e: {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": i, "is_error": is_error, "content": json.dumps(e)}]}}
    return [json.dumps(m) for m in (
        {"type": "system", "subtype": "init", "tools": list(tools)},
        call("a", TOOLS[0]), answer("a", event),
        call("b", TOOLS[1]), answer("b", {**event, "colorId": "5"}),
        {"type": "result", "result": "Done.", "session_id": "s"},
    )] + ["not json"]


out = parse(stream())
assert [(e["title"], e["category"]) for e in out["events"]] == [("Schůzka", "Přátelé")], "an update replaces the card"
assert (out["reply"], out["session"]) == ("Done.", "s")
assert parse(stream(is_error=True))["events"] == [], "a failed call shows no card"
assert "není připojený" in parse(stream(tools=[]))["reply"]
assert COLORS["10"][0] == "Práce" and COLORS["5"][0] == "Přátelé"

listing = {"events": [{"id": "a_1", "summary": "Tenis", "colorId": "6", "start": {"dateTime": "2027-01-24T17:00:00Z"}, "end": {"dateTime": "2027-01-24T18:00:00Z"}},
                      {"id": "a_2", "start": {"date": "2027-01-26"}, "end": {"date": "2027-01-27"}, "colorId": "9"}]}


def listed(answer, **given):
    return parse([json.dumps(m) for m in (
        {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "l", "name": LIST, "input": given}]}},
        {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "l", "content": json.dumps(answer)}]}},
    )], (LIST,))


assert [(e["title"], e["color"]) for e in listed(listing)["events"]] == [("Tenis", "#f4511e"), ("", "#3f51b5")]
assert listed({"summary": "calendar"}).get("answered"), "an empty calendar is a valid answer"
assert not parse([], (LIST,)).get("answered"), "no answer must not wipe the agenda"
holidays = listed(listing, calendarId=HOLIDAYS)
assert holidays["events"][0]["holiday"] and not holidays.get("answered"), "holidays alone must not wipe the agenda"


def used(*steps):
    out = [json.dumps({"type": "system", "subtype": "init", "tools": list(TOOLS)})]
    for i, (name, given, answer, bad) in enumerate(steps):
        out.append(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": str(i), "name": name, "input": given}]}}))
        out.append(json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": str(i), "is_error": bad, "content": json.dumps(answer)}]}}))
    return parse(out)


assert CALENDARS in TOOLS, "the chat may look which calendars there are"
with contextlib.redirect_stdout(io.StringIO()) as said:
    assert used((CALENDARS, {}, {"calendars": [{"id": "shared", "summary": "Sdílený"}]}, False))["events"] == []
assert not said.getvalue(), "a list of calendars is an expected answer"
looked = (LIST, {}, listing, False)
gone = used(looked, (DELETE, {"eventId": "a_1"}, {"id": "a_1", "status": "cancelled"}, False))
assert gone["deleted"] == ["a_1"] and gone["events"] == [], "looking something up shows no cards"
assert used(looked, (DELETE, {"eventId": "a_1"}, "no", True))["deleted"] == [], "a failed delete must not hide the event"
made = (TOOLS[0], {}, {**listing["events"][0], "id": "n"}, False)
assert used(made, (DELETE, {"eventId": "n"}, {}, False))["events"] == [], "made and deleted in one go"

# The extra calendar is shown, but nothing that writes or searches the web gets it.
import app
from unittest import mock
match = {"events": [{"id": "w", "summary": "Výstava", "start": {"dateTime": "2099-12-24T10:00:00Z"}, "end": {"dateTime": "2099-12-24T11:00:00Z"}}]}


def google(server, tool, args):
    return match if args.get("calendarId") == app.EXTRA else {} if args.get("calendarId") else listing


with mock.patch.object(app.gmcp, "connected", lambda: True), mock.patch.object(app.gmcp, "call", google):
    assert [e["id"] for e in app.read_calendar()] == ["a_1", "a_2"], "without asking for it the extra calendar stays out"
    both = app.read_calendar(extra=True)
    assert [(e["id"], e["category"], e["colored"]) for e in both if e["extra"]] == [("w", "Událost", False)]
assert [e["id"] for e in app.own(both)] == ["a_1", "a_2"]


with mock.patch.object(app, "EXTRA", ""), mock.patch.object(app.gmcp, "connected", lambda: True), mock.patch.object(app.gmcp, "call", google):
    assert not any(e["extra"] for e in app.read_calendar(extra=True)), "without one in the settings there is no extra calendar"


def refused(server, tool, args):
    if args.get("calendarId") == app.EXTRA:
        raise app.gmcp.Refused("gone")
    return google(server, tool, args)


app.answers.clear()
with mock.patch.object(app.gmcp, "connected", lambda: True), mock.patch.object(app.gmcp, "call", refused):
    assert len(app.read_calendar(extra=True)) == 2, "a missing extra calendar must not take the others with it"
# Google allows about 5000 calls a day, so a whole day of reading every minute has to stay far below that.
app.answers.clear()
asked, clock = [], [1_900_000_000.0]
with mock.patch.object(app.gmcp, "connected", lambda: True), mock.patch.object(app.gmcp, "call", lambda s, t, args: asked.append(args.get("calendarId")) or google(s, t, args)), \
        mock.patch.object(app.time, "time", lambda: clock[0]):
    for _ in range(24 * 60):
        assert len(app.read_calendar(extra=True)) == 3, "what is remembered is still shown"
        clock[0] += 60
assert asked.count(None) == 1440 and len(asked) < 1700, len(asked)
through_claude = listed(match, calendarId=app.EXTRA)
assert through_claude["events"][0]["extra"] and not through_claude.get("answered"), "it alone must not wipe the agenda"

# An occurrence renamed by itself leaves the series, so that its place is not written to the others and the two titles are not looked up in turns.
days = [{"id": f"s_{i}", "series": "s", "title": title} for i, title in enumerate(("Kurz", "Kurz v nové učebně", "kurz"))]
assert [e["series"] for e in app.apart(days)] == ["s", "s_1", "s"]
# Without the login only four months are read: the later ones stay as they were last read, and nothing is there twice.
event, shown = lambda i, days: {"id": i, "start": {"date": f"{app.datetime.now() + app.timedelta(days):%Y-%m-%d}"}}, []
app.agenda["raw"] = [event("deleted since", 20), event("far", 300), event("moved", 300)]
with mock.patch.object(app.gmcp, "connected", lambda: False), mock.patch.object(app, "read_calendar", lambda **k: [event("near", 10), event("moved", 30)]), \
        mock.patch.object(app, "show", lambda raw: shown.append([e["id"] for e in raw])), mock.patch.object(app, "update", lambda *a: None):
    app.refresh_agenda()
assert shown == [["near", "moved", "far"]], shown

# A run that started without the calendar is repeated, one that had it never is.
runs, app.time.sleep = [], lambda s: None
app.run_claude = lambda *a: runs.append(a) or stream(tools=TOOLS if len(runs) == 2 else [])
app.agenda["raw"] = None
assert "není připojený" not in app.ask("schůzka")["reply"] and len(runs) == 2
runs.extend([None, None])
assert "není připojený" in app.ask("schůzka")["reply"] and len(runs) == 7
runs.clear()
app.run_claude = lambda *a: runs.append(a) or ['{"type": "result", "is_error": true, "result": "Not logged in · Please run /login"}']
assert app.ask("schůzka")["reply"].startswith("Vypršelo") and len(runs) == 1, "asking again would not help"
assert (app.HERE / "calendar-widget.js").read_text(encoding="utf-8").strip() in (app.HERE / "README.md").read_text(encoding="utf-8"), "the README shows the widget as it is"
print("ok")
