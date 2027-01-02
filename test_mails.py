import contextlib
import io
import json
import tempfile
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path

import mails

COLORS = {"3": ("Kultura", "concerts", "#8e24aa"), "8": ("Ostatní", "else", "#616161")}
NOW = datetime(2027, 1, 22, 12)
event = lambda i, title, start, end, **more: {"id": i, "title": title, "start": {"dateTime": start}, "end": {"dateTime": end}, "location": "", "holiday": False, **more}
CALENDAR = [event("past", "Ranní", "2027-01-22T08:00:00+01:00", "2027-01-22T09:00:00+01:00"), event("film", "Kino", "2027-01-22T14:00:00Z", "2027-01-22T15:00:00Z")]
MAIL = {"from": "a@b.cz", "subject": "Potvrzení", "sent": "2027-01-22T11:00", "text": "x"}
asked = []


def plan(*changes):
    return mails.plan(MAIL, CALENDAR, COLORS, lambda *a: asked.append(a) or {"changes": list(changes)}, NOW)


assert plan() == []
assert [(e["event"], e["title"], e["start"]) for e in asked[0][0]["calendar"]] == [(0, "Kino", "2027-01-22T15:00")], "coming events only, in local time"
(what, args), = plan({"do": "add", "title": " Loutkové\n divadlo", "start": "2027-01-23T18:00", "category": "3"})
assert what == "add" and (args["summary"], args["startTime"], args["endTime"], args["colorId"], args["allDay"]) == ("Loutkové divadlo", "2027-01-23T18:00:00", "2027-01-23T19:00:00", "3", False)
assert plan({"do": "add", "title": "Dávno", "start": "2027-01-21T18:00"}) == [] == plan({"do": "add", "title": "Naopak", "start": "2027-01-23T18:00", "end": "2027-01-23T17:00"})
assert plan({"do": "cancel", "event": 0, "start": "2027-01-22T15:00"}) == [("cancel", CALENDAR[1])]
for wrong in ({"event": 0, "start": "2027-01-22T17:00"}, {"event": 5, "start": "2027-01-22T15:00"}, {"event": -1, "start": "2027-01-22T15:00"}, {"start": "2027-01-22T15:00"}, {"event": 0, "start": "zítra"}):
    assert plan({"do": "cancel", **wrong}) == [], wrong
try:
    mails.plan(MAIL, [], COLORS, lambda *a: None, NOW)
    raise AssertionError("a silent Claude has to be reported, or the e-mail is lost")
except RuntimeError:
    pass


class Box:
    uids = [3, 9]

    def select(self, name, readonly):
        assert readonly
        return "OK", [b"2"]

    def response(self, name):
        return name, [b"7" if name == "UIDVALIDITY" else str(self.uids[-1] + 1).encode()]

    def uid(self, command, *args):
        if command == "SEARCH":
            first = int(args[1].split(":")[0])
            return "OK", [" ".join(str(u) for u in self.uids if u >= first or u == self.uids[-1]).encode()]
        m = EmailMessage()
        m["From"], m["Subject"], m["Date"] = "Divadlo <no-reply@example.com>", "Vstupenka " + args[0], "Fri, 22 Jan 2027 10:16:00 +0100"
        m.set_content("<p>Termín: 22. 1. 2027</p>", subtype="html")
        return "OK", [(b"", m.as_bytes()), b")"]


mails.SEEN = Path(tempfile.mkdtemp()) / "seen.json"
box = Box()
assert list(mails.new(box)) == [] and mails.seen() == [7, 9], "the old mailbox is not read"
assert list(mails.new(box)) == []
box.uids = [3, 9, 12, 14]
first = next(iter(mails.new(box)))
assert first[:2] == (7, 12) and first[2]["subject"] == "Vstupenka 12" and first[2]["from"] == "no-reply@example.com" and "22. 1. 2027" in first[2]["text"]
assert len(list(mails.new(box))) == 2, "not done yet, so it comes again"
mails.done(7, 12)
assert [u for _, u, _ in mails.new(box)] == [14]
box.uid = lambda command, *args: Box.uid(box, command, *args) if command == "SEARCH" else ("OK", [(b"", b"Content-Type: text/plain; charset=x-unknown\r\n\r\nKDY: 22-12-2026"), b")"])
with contextlib.redirect_stdout(io.StringIO()):
    assert "22-12-2026" in next(iter(mails.new(box)))[2]["text"], "an e-mail that cannot be parsed must not hold up the later ones"
print("mails ok")
