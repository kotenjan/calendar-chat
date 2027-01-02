from tidy import tidy, update

COLORS = {"3": ("Kultura", "", "#8e24aa"), "10": ("Práce", "", "#0b8043")}


def ev(id, title, start, end, **more):
    return {"id": id, "title": title, "start": {"dateTime": f"2027-01-23T{start}:00+01:00"}, "end": {"dateTime": f"2027-01-23T{end}:00+01:00"},
            "location": "", "color": "#039be5", "category": "Událost", "holiday": False, "colored": True, "mail": False, **more}


mine, mail = ev("a", "Kino", "19:30", "20:30", color="#8e24aa"), ev("b", "Casablanca", "19:30", "21:00", mail=True, colored=False, location="Royal")
work, after = ev("c", "Porada", "20:00", "21:00", colored=False), ev("d", "Taxi", "21:00", "21:30")
day = [mail, mine, work, after]
asked = []


def ask(question, system):
    asked.append(question)
    same = [p["id"] for p in question["pairs"] if {p["a"]["title"], p["b"]["title"]} == {"Kino", "Casablanca"}]
    return {"same": same, "events": [{"id": e["id"], "category": "3" if e["title"] == "Casablanca" else "10"} for e in question["events"]]}


memory = {}
update(memory, day, lambda *_: None, {})
assert [e["id"] for e in tidy(day, memory, COLORS)] == ["b", "a", "c", "d"], "without an answer nothing is hidden"
update(memory, day, ask, {})
update(memory, day, ask, {})
assert len(asked) == 1, "the same calendar is judged once"
a, c, d = tidy(day, memory, COLORS)
assert (a["id"], a["location"], a["merged"], a["color"]) == ("a", "Royal", ["Casablanca"], "#8e24aa")
assert (a["clash"], c["clash"], "clash" in d) == (["Porada"], ["Kino"], False), "touching ends do not collide"
assert (c["category"], c["color"]) == ("Práce", "#0b8043")
assert "merged" not in mine and mine["location"] == "", "the original list stays as it was"
update(memory, [mine], ask, {})
assert memory == {"same": {}, "category": {}}, "old verdicts are forgotten"
three = [mine, mail, ev("e", "Casablanca", "19:30", "21:00", mail=True)]
update(memory, three, lambda q, s: {"same": [p["id"] for p in q["pairs"]], "events": []}, {})
assert [(e["id"], len(e["merged"])) for e in tidy(three, memory, COLORS)] == [("a", 2)]
unnamed = tidy([ev("f", "", "20:00", "21:00"), work], {}, COLORS)
assert [e["clash"] for e in unnamed] == [["Porada"], ["(bez názvu)"]], "an event without a title can be told in a collision too"
asked, memory = [], {}
for _ in range(2):
    update(memory, [work], lambda q, s: asked.append(q) or {"same": [], "events": []}, {})
assert len(asked) == 1, "an event the answer forgot is not asked about every minute"
print("ok")
