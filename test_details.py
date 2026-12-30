import json
from datetime import datetime

from details import add_links, changes, read, waiting

NOW = datetime(2027, 1, 27, 14)
event = lambda i, title, day, **more: {"id": i, "series": i, "title": title, "location": "", "description": "", "holiday": False, "mail": False, "category": "Kultura",
                                       "start": {"dateTime": f"2027-01-{day}T10:00:00+01:00"}, "end": {"dateTime": f"2027-01-{day}T11:00:00+01:00"}, **more}
night = [event("r_1", "noc v muzeu", 28, series="r"), event("r_2", "noc v muzeu", 29, series="r")]
assert [e["id"] for e in waiting([event("old", "Kino", 26), event("h", "Vánoce", 28, holiday=True), event("n", "", 28), *night], {}, NOW)] == ["r_1"]
assert waiting(night, {"r": {"title": "noc v muzeu"}}, NOW) == [] and waiting(night, {"r": {"title": "kino"}}, NOW), "a renamed event is looked up again"

LINK = "https://example.com/noc"
found = {"public": True, "title": "Noc v Muzeu", "location": "Městské muzeum, Dlouhá 1, Kocourkov", "link": LINK}
memory, given = changes(night[0], found)
assert given == {"summary": "Noc v Muzeu", "location": "Městské muzeum, Dlouhá 1, Kocourkov", "description": LINK} and memory == {"title": "noc v muzeu", "link": LINK}
assert "summary" not in changes(night[0], {**found, "title": "Museum night"})[1], "only capital letters may change"
assert changes(night[0], {**found, "public": False})[1] == {"summary": "Noc v Muzeu"}
class_ = event("g", "Výstava", 28, location="Galerie U Mostu", description="Vstup zadarmo")
assert changes(class_, {**found, "title": "Výstava"})[1] == {"description": f"Vstup zadarmo\n\n{LINK}"}, "another place must not replace the user's"
assert changes(class_, {**found, "location": "Galerie U Mostu, Krátká 2, Kocourkov"})[1]["location"] == "Galerie U Mostu, Krátká 2, Kocourkov"
assert "location" not in changes({**class_, "location": "https://a.cz"}, {**found, "location": "https://a.cz, Kocourkov"})[1]
for bad in ("javascript:alert(1)", "https://a.cz/ x", 'https://a.cz/"x', ""):
    assert "description" not in changes(night[0], {**found, "link": bad})[1], bad
assert changes({**class_, "description": f"Text\n\n{LINK}"}, {**found, "link": ""}, {"link": LINK})[1]["description"] == "Text"

shown, = add_links([{**night[0], "title": "Noc v Muzeu"}], {"r": memory})
assert shown["web"] == LINK and "description" not in shown and "series" not in shown
assert add_links([class_], {"g": {"title": "něco jiného", "link": LINK}})[0]["web"] == ""
mail = event("m", "kino", 28, mail=True)
assert add_links([mail], {"m": changes(mail, {**found, "title": "Kino"})[0]})[0]["title"] == "Kino", "Google does not let its own e-mail events be changed"


def stream(result, link=LINK):
    return [json.dumps(m) for m in (
        {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "a", "name": "WebSearch", "input": {"query": "x"}}]}},
        {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "a", "content": result}]}},
        {"type": "result", "structured_output": {**found, "link": link}})] + ["not json"]


assert read(stream(f'Links: [{{"url":"{LINK}"}}]'))["link"] == LINK
assert read(stream("nothing"))["link"] == "", "an invented link is refused"
assert read([]) is None
print("details ok")
