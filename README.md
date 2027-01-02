# Calendar chat

Write what you want in a chat and it lands in Google Calendar. A web app made for the phone. The interface is in Czech, messages can be in any language.

![Month view with a warning about two colliding events, and the chat](screenshot.png)

*The pictures show made-up data.*

## What it does

- **Chat.** "Tomorrow at 19 dinner with friends", "move it to eight", "delete the dentist". When you name no day, it means the day you have open in the calendar.
- **Month view** with a colour for each category (work, friends, family, health, sport, trips, culture, other) and with Czech public holidays.
- **Duplicates and collisions.** One thing recorded twice, for example by hand and from a ticket e-mail, is shown once. Two different things at the same time are both shown, with a warning. This changes only the view, nothing in Google.
- **Details from the web.** For public events it finds the address and the link, and it puts capital letters in titles right.
- **Bookings from e-mail** (optional). A confirmed booking or a cancellation in your mailbox gets into the calendar.
- **[iPhone widget](#the-iphone-widget)** with the next days.

## How it works

A Python program without any packages starts Claude Code without a screen (`claude -p`). The chat gets the tools of the Google Calendar connector and nothing else, so Claude has no shell and no files. When Claude reads the web or an e-mail, it has no calendar at hand: it only returns data, which the app checks before it lets anything be written.

## What you need

- Python 3.12 or newer. The app needs no packages.
- [Claude Code](https://code.claude.com/docs) on the same computer, logged in with `claude auth login`. The app uses up the limits of your Claude plan.
- The Google Calendar connector in the same Claude account (claude.ai, Settings, Connectors). `claude mcp list` then shows `claude.ai Google Calendar`.

## Run it

```sh
git clone https://github.com/kotenjan/calendar-chat
cd calendar-chat
python3 app.py
```

The app then listens at `http://127.0.0.1:8766`, only for the computer it runs on. **It has no login of its own:** whoever reaches it can read and change everything in it. To use it on a phone, put a reverse proxy with HTTPS and a login in front of it, open it there and add it to the Home Screen.

## The iPhone widget

![The widget with made-up data](preview.png)

A widget for the Home Screen, small or medium, written in JavaScript for the app [Scriptable](https://scriptable.app).

It shows the next days on which something happens, side by side: two in the small widget, four in the medium one. Each event has a stripe in the colour of its category. A day with a collision is red and the colliding events have ⚠, a day with a public holiday or an all-day event is yellow. What does not fit is counted ("+2 další").

A tap opens the app. ↻ loads the data again and a ring runs once around the arrow, so you can see that the tap worked. The parameter `2` in the settings of the widget shows what follows after the first widget. The look is chosen in `DESIGN` at the top of the script:

| `DESIGN` | Look |
|---|---|
| `tmavy` | Columns of days with stripes, always dark. The one in the picture. |
| `bloky`, `syty` | Columns with events in boxes, in pale or full colours. |
| `minimal` | Columns with the number of the day and dots. |
| `seznam` | A list, in the medium widget next to today's date. |
| `mesic` | The whole month with dots, in the medium widget next to a list. |

**Put it on the phone**

1. Open `/widget` of the app on the iPhone and tap **Zkopírovat skript**. The page shows the widget with your data and puts the address of your app into the copy, in the file there is `https://your-app.example`. Copying needs HTTPS.
2. Make a new script in Scriptable and paste it there. Once is enough, from then on the script updates itself.
3. Add a Scriptable widget to the Home Screen, choose the script and set **When Interacting** to **Run Script**, so that ↻ works (Scriptable 1.8 or newer).

Scriptable cannot fill in a login page, so the proxy has to let the phone in without one.

**How the code works**

- `update()` downloads the script from your app and, when it is newer, writes it over the one on the phone; it is used from the next refresh on. What you have in `DESIGN`, `BASE` and `OPEN` stays.
- `load()` asks the app for `/events.json` and keeps the answer on the phone. When the app does not answer, the widget shows the last data and the word OFFLINE.
- `draw()` puts the widget together from the data.
- iOS runs the script again by itself, at the earliest after 15 minutes.

<details>
<summary><b>The code</b> (<a href="calendar-widget.js">calendar-widget.js</a>, 362 lines)</summary>

```js
// Kalendář pro Scriptable. Vzhled: tmavy (stejný jako web), bloky, syty, minimal, seznam, mesic.
const DESIGN = "tmavy";
// Parametr widgetu 2 ukáže, co následuje po prvním widgetu (u měsíce další měsíc).
const BASE = "https://your-app.example"; // stránka /widget sem doplní svoji adresu
// Hned na začátku, aby šla opravit i verze, která dál spadne.
if (!args.widgetAction) await update("// Kalendář pro Scriptable", "/calendar-widget.js");
const OPEN = BASE; // co otevře klepnutí
const SMALL = config.widgetFamily === "small";
const PAGE = Number(args.widgetParameter) || 1;
const DAYS = SMALL ? 2 : 4; // sloupců vedle sebe
const WIDTH = SMALL ? 67 : 75; // šířka sloupce v bodech
const DARK = DESIGN === "tmavy"; // barvy jako v index.html
const MAX = DARK ? 4 : 3; // víc událostí se do sloupce nevejde
const TEXT = DARK ? new Color("#f2f3f5") : Color.dynamic(new Color("#17181c"), new Color("#f1f2f4"));
const DIM = DARK ? new Color("#989da8") : Color.dynamic(new Color("#62656e"), new Color("#9da1ab"));
const RED = DARK ? new Color("#ff7a70") : Color.dynamic(new Color("#c62828"), new Color("#ef5350"));
const YELLOW = DARK ? new Color("#ffd54f") : Color.dynamic(new Color("#a87800"), new Color("#ffd54f")); // celodenní události a svátky
const WHITE = new Color("#ffffff");
const BACK = DARK ? new Color("#101216") : Color.dynamic(new Color("#ffffff"), new Color("#1b1d22"));

// Novou verzi si skript stáhne sám a použije ji při příštím obnovení. Ikona, DESIGN, BASE a OPEN zůstanou, jak je máš.
async function update(name, path) {
  try {
    const request = new Request(BASE + path);
    request.timeoutInterval = 5;
    const code = await request.loadString();
    if (!code.startsWith(name) || !code.endsWith("Script.complete();\n")) return; // chyba serveru, nebo jen kus skriptu
    const local = FileManager.local(), fm = local.isFileStoredIniCloud(module.filename) ? FileManager.iCloud() : local;
    const old = fm.readString(module.filename);
    const head = old.slice(0, Math.max(0, old.indexOf(name))); // sem si Scriptable ukládá ikonu
    const fresh = head + code.replace(/^const (DESIGN|BASE|OPEN) = .*$/gm, line => old.match(new RegExp("^" + line.split("=")[0] + "=.*$", "m"))?.[0] ?? line);
    if (fresh !== old) fm.writeString(module.filename, fresh);
  } catch {} // bez spojení zůstane dosavadní verze
}

// Ťuknutí na ↻ spustí skript dvakrát: napřed jako akci, která ho jen spočítá, a hned potom znovu, aby vykreslil nová data.
async function load() {
  const fm = FileManager.local();
  const cache = fm.joinPath(fm.cacheDirectory(), "kalendar.json");
  if (args.widgetAction && fm.fileExists(cache)) return {events: JSON.parse(fm.readString(cache))};
  let problem;
  try {
    const request = new Request(BASE + "/events.json");
    request.timeoutInterval = 10;
    const events = await request.loadJSON();
    if (Array.isArray(events)) {
      fm.writeString(cache, JSON.stringify(events));
      return {events};
    }
    problem = events.error;
  } catch {
    problem = "Appka neodpovídá. Zkontroluj připojení.";
  }
  return fm.fileExists(cache) ? {events: JSON.parse(fm.readString(cache)), offline: true} : {problem};
}
const moment = t => new Date(t.dateTime ?? t.date + "T00:00");
const midnight = (date, days = 0) => new Date(date.getFullYear(), date.getMonth(), date.getDate() + days);
const czech = (date, options) => date.toLocaleDateString("cs-CZ", options);
const clock = date => date.toLocaleTimeString("cs-CZ", {hour: "numeric", minute: "2-digit"});

function dayName(day, today) {
  if (+day === +today) return "DNES";
  if (+day === +midnight(today, 1)) return "ZÍTRA";
  return czech(day, {weekday: "short", day: "numeric", month: "numeric"}).toUpperCase();
}

// Dny, kdy něco začíná. Vícedenní událost patří do každého z nich, který zabírá, a v měsíci (every) do všech svých dnů.
// Čas je začátek, poslední den konec. Začátek z dřívějška by pod nápisem DNES lhal.
function busyDays(events, now, every) {
  const today = midnight(now);
  const coming = events
    .map(e => ({...e, allDay: !!e.start.date, from: moment(e.start), to: moment(e.end)}))
    .filter(e => e.to > now)
    .map(e => ({...e, day: midnight(e.from < today ? today : e.from), long: e.allDay || e.to > +midnight(e.from, 1) + 6 * 36e5}))
    .sort((a, b) => !!b.holiday - !!a.holiday || b.allDay - a.allDay || a.from - b.from);
  const spread = e => { const all = []; for (let day = e.day; day < e.to; day = midnight(day, 1)) all.push(+day); return all; };
  return [...new Set(coming.flatMap(e => every && e.long ? spread(e) : [+e.day]))].sort((a, b) => a - b).map(time => {
    const day = new Date(time);
    const inside = coming.filter(e => (e.long ? e.day <= day && e.to > day : +e.day === time))
      .map(e => ({...e, when: e.allDay ? "" : e.from >= day ? clock(e.from) : e.to <= midnight(day, 1) ? "do " + clock(e.to) : ""}));
    return {day, name: dayName(day, today), events: inside, allDay: inside.some(e => e.start.date),
      clash: inside.some(e => e.clash && (!e.long || e.clash.some(name => inside.some(o => o !== e && (o.title || "(bez názvu)") === name))))}; // výlet nekoliduje každý den
  });
}

function addLeft(stack, string, font, color, lines = 1) {
  const line = stack.addStack();
  const text = line.addText(string);
  text.font = font;
  text.textColor = color;
  text.lineLimit = lines;
  line.addSpacer();
}

function addCenter(stack, string, font, color) {
  const line = stack.addStack();
  line.size = new Size(WIDTH, 12); // bez pevné výšky by iOS název v plném sloupci zmenšil
  line.addSpacer();
  const text = line.addText(string);
  text.font = font;
  text.textColor = color;
  text.lineLimit = 1;
  text.minimumScaleFactor = 0.7; // mezery po stranách uberou místo, delší název se radši zmenší
  line.addSpacer();
}

function addDot(stack, color, size) {
  const dot = stack.addStack();
  dot.size = new Size(size, size);
  dot.cornerRadius = size / 2;
  dot.backgroundColor = color;
}

// Na světlé barvě (žlutá) tmavé písmo, jinak bílé.
function ink(hex) {
  const [r, g, b] = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16));
  return r * 0.299 + g * 0.587 + b * 0.114 > 165 ? new Color("#17181c") : WHITE;
}

// Den s kolizí je červený, den s celodenní událostí (i svátkem) žlutý, jako na webu.
const dayColor = (busy, other) => busy?.clash ? RED : busy?.allDay ? YELLOW : other;

// --- Sloupce: tmavy, bloky, syty, minimal ---

function drawBox(column, e, lines) {
  const box = column.addStack();
  box.layoutVertically();
  box.size = new Size(WIDTH, 0);
  box.setPadding(2, 5, 2, 3);
  box.cornerRadius = 5;
  if (e.holiday) {
    box.backgroundColor = new Color("#ffd54f");
    addLeft(box, e.title, Font.boldSystemFont(10), new Color("#17181c"), 2);
    return;
  }
  const solid = DESIGN === "syty";
  const color = solid ? ink(e.color) : TEXT;
  box.backgroundColor = new Color(e.color, solid ? 1 : 0.35);
  if (e.when) addLeft(box, e.when, Font.mediumSystemFont(9), color);
  addLeft(box, e.title || "(bez názvu)", solid ? Font.semiboldSystemFont(10) : Font.systemFont(10), color, lines);
}

// Proužek je barevné pozadí, které vlevo vykukuje, takže je vždy vysoký jako text.
function drawBar(column, e, lines, size) {
  const bar = column.addStack();
  bar.size = new Size(WIDTH, 0);
  bar.setPadding(0, 3, 0, 0);
  bar.backgroundColor = new Color(e.color);
  const box = bar.addStack();
  box.layoutVertically();
  box.size = new Size(WIDTH - 3, 0);
  box.setPadding(0, 5, 0, 0);
  box.backgroundColor = BACK;
  addLeft(box, e.title || "(bez názvu)", Font.semiboldSystemFont(size), e.holiday ? YELLOW : TEXT, e.holiday ? 2 : lines);
  // Znak za výstrahou drží barvu textu, jinak by z ní iOS udělal žluté emoji.
  if (e.when) addLeft(box, (e.clash ? "⚠\u{FE0E} " : "") + e.when, e.clash ? Font.boldSystemFont(size - 1) : Font.systemFont(size - 1), e.clash ? RED : DIM);
}

function drawPlain(column, e, lines) {
  const box = column.addStack();
  box.layoutVertically();
  box.size = new Size(WIDTH, 0);
  const top = box.addStack();
  top.centerAlignContent();
  addDot(top, e.holiday ? YELLOW : new Color(e.color), 6);
  top.addSpacer(4);
  if (!e.when) {
    addLeft(top, e.title || "(bez názvu)", e.holiday ? Font.boldSystemFont(10) : Font.systemFont(10), e.holiday ? YELLOW : TEXT, 2);
  } else {
    addLeft(top, e.when, Font.systemFont(9), DIM);
    addLeft(box, e.title || "(bez názvu)", Font.systemFont(10), TEXT, lines);
  }
}

function drawColumns(widget, days, offline) {
  const row = widget.addStack();
  row.topAlignContent();
  row.spacing = 6;
  let spacing = DARK ? 5 : 1.7;
  const columns = days.slice((PAGE - 1) * DAYS, PAGE * DAYS).map((busy, i) => {
    const {day, name, events} = busy;
    const column = row.addStack();
    column.layoutVertically();
    column.size = new Size(WIDTH, 0);
    const color = dayColor(busy, DIM);
    if (DESIGN === "minimal") {
      const head = column.addStack();
      head.bottomAlignContent();
      const number = head.addText(String(day.getDate()));
      number.font = Font.lightSystemFont(20);
      number.textColor = dayColor(busy, TEXT);
      head.addSpacer(3);
      addLeft(head, offline && i === 0 ? "OFFLINE" : name.split(" ")[0], Font.boldSystemFont(9), color);
    } else {
      addCenter(column, name + (offline && i === 0 ? " · OFFLINE" : ""), Font.boldSystemFont(9), color);
    }
    const shown = events.length > MAX ? events.slice(0, 3) : events;
    const more = events.length > shown.length, timed = shown.filter(e => e.when).length;
    const size = timed > 3 ? 10 : 11; // čtyři události s časem se vejdou jen menším písmem
    // Pod nadpisem je na události 99 bodů. Vyšší obsah by iOS vystředil a tlačítko ↻ by sjelo dolů, proto se mezery zmenší podle nejplnějšího sloupce.
    spacing = Math.min(spacing, (99 - 1.23 * (size * shown.length + (size - 1) * timed + 9 * more)) / (shown.length + more));
    for (const e of shown) (DARK ? drawBar : DESIGN === "minimal" ? drawPlain : drawBox)(column, e, events.length > 2 ? 1 : 3, size);
    if (more) addLeft(column, "+" + (events.length - 3) + (events.length < 8 ? " další" : " dalších"), Font.systemFont(9), DIM);
    return column;
  });
  for (const column of columns) column.spacing = spacing;
  if (columns.length < DAYS) row.addSpacer(); // plná řada by se s ní nevešla na šířku a posunula by tlačítko
}

// --- Řádky: seznam, mesic ---

function drawList(parent, days, width, skip = (PAGE - 1) * 7) {
  const rows = days.flatMap(({day, name, events}) => events.map((e, i) => ({e, day, name, first: i === 0})));
  rows.slice(skip, skip + 7).forEach(({e, day, name, first}, i) => {
    const line = parent.addStack();
    line.size = new Size(width, 15.8);
    line.centerAlignContent();
    const label = line.addStack();
    label.size = new Size(SMALL ? 33 : 44, 0);
    const short = SMALL && name.includes(" ") ? czech(day, {day: "numeric", month: "numeric"}).replace(" ", "") : name.replace(". ", ".");
    addLeft(label, first || i === 0 ? short : "", Font.boldSystemFont(8), DIM);
    addDot(line, e.holiday ? YELLOW : new Color(e.color), 6);
    line.addSpacer(4);
    if (e.when && !SMALL) {
      const slot = line.addStack();
      slot.size = new Size(36, 0);
      addLeft(slot, e.when, Font.systemFont(9), DIM);
    }
    addLeft(line, e.title || "(bez názvu)", e.holiday ? Font.boldSystemFont(11) : Font.systemFont(11), e.holiday ? YELLOW : TEXT);
  });
}

function drawAgenda(widget, days, now, offline) {
  if (SMALL) return drawList(widget, days, 140);
  const row = widget.addStack();
  row.topAlignContent();
  const left = row.addStack();
  left.layoutVertically();
  left.size = new Size(66, 0);
  addLeft(left, czech(now, {weekday: "long"}).toUpperCase(), Font.boldSystemFont(9), RED);
  addLeft(left, String(now.getDate()), Font.lightSystemFont(44), TEXT);
  addLeft(left, offline ? "OFFLINE" : czech(now, {month: "long"}), Font.systemFont(10), DIM);
  row.addSpacer(8);
  const list = row.addStack();
  list.layoutVertically();
  drawList(list, days, 244);
}

function drawMonth(widget, days, covered, now, offline) {
  const today = midnight(now);
  const first = new Date(now.getFullYear(), now.getMonth() + PAGE - 1, 1);
  const monday = midnight(first, -((first.getDay() + 6) % 7)), next = new Date(first.getFullYear(), first.getMonth() + 1, 1);
  const weeks = Math.ceil((next - monday) / 6048e5 - 0.1); // desetina kvůli přechodu na letní čas
  const byDay = new Map(covered.map(d => [+d.day, d]));
  const row = widget.addStack();
  row.topAlignContent();
  const month = row.addStack();
  month.layoutVertically();
  month.size = new Size(140, 0);
  addLeft(month, czech(first, {month: "long"}).toUpperCase() + (offline ? " · OFFLINE" : ""), Font.boldSystemFont(9), RED);
  const week = (cells, height) => {
    const line = month.addStack();
    for (const {string, color, bold, dots = [], filled} of cells) {
      const cell = line.addStack();
      cell.layoutVertically();
      cell.size = new Size(20, height);
      cell.cornerRadius = 5;
      if (filled) cell.backgroundColor = RED;
      const top = cell.addStack();
      top.addSpacer();
      const text = top.addText(string);
      text.font = bold ? Font.boldSystemFont(9) : Font.systemFont(9);
      text.textColor = filled ? WHITE : color;
      text.lineLimit = 1;
      top.addSpacer();
      if (!dots.length) continue;
      const bottom = cell.addStack();
      bottom.spacing = 1;
      bottom.addSpacer();
      dots.forEach(dot => addDot(bottom, filled ? WHITE : new Color(dot), 4));
      bottom.addSpacer();
    }
  };
  week(["po", "út", "st", "čt", "pá", "so", "ne"].map(string => ({string, color: DIM})), 13);
  for (let start = monday; start < next; start = midnight(start, 7)) {
    week([0, 1, 2, 3, 4, 5, 6].map(i => {
      const day = midnight(start, i), busy = byDay.get(+day);
      if (day.getMonth() !== first.getMonth()) return {string: " ", color: DIM};
      return {
        string: String(day.getDate()),
        color: dayColor(busy, day < today || i > 4 ? DIM : TEXT),
        bold: !!busy,
        filled: +day === +today,
        dots: (busy?.events ?? []).filter(e => !e.holiday).slice(0, 3).map(e => e.color),
      };
    }), Math.min(18, 87 / weeks));
  }
  if (SMALL) return;
  row.addSpacer(10);
  const list = row.addStack();
  list.layoutVertically();
  drawList(list, days.filter(d => d.day >= first), 170, 0);
}

// Kolem šipky po každém ťuknutí jednou oběhne kroužek, ve všech widgetech, protože iOS pak obnoví všechny. Otočit obrázek Scriptable neumí, změnu hodnoty kruhu ale animuje sám iOS.
function addArrow(button) {
  const fm = FileManager.local(), file = fm.joinPath(fm.libraryDirectory(), "sipka.txt"); // cache se mezi ťuknutím a vykreslením sdílet nemusí
  let taps = fm.fileExists(file) ? Number(fm.readString(file)) : 0;
  if (args.widgetAction) try { fm.writeString(file, String(++taps)); } catch {} // kvůli šipce nesmí spadnout obnovení
  // Čtyři kruhy přes sebe se po ťuknutích střídají: čeká na začátku, oběhne, zprůhlední a neviditelně se vrátí.
  // Hodnoty nejsou 0 a 100, aby to pro iOS byl pořád stejný tvar, jinak by ho mohl jen prolnout.
  let ring = button;
  if (button.addProgress) for (let i = 0; i < 4; i++) {
    const phase = (taps + i) % 4;
    ring = ring.addProgress(phase === 1 || phase === 2 ? 99.9 : 0.1, {progressColor: new Color("#c9cdd4", phase < 2 ? 1 : 0), trackColor: new Color("#262a32", 0), thickness: 1.5});
    ring.size = new Size(20, 20);
  }
  const text = ring.addText("↻");
  text.font = Font.semiboldSystemFont(11);
  text.textColor = TEXT;
}

// Klepnutí spustí skript znovu přímo ve widgetu. Umí to Scriptable 1.8 a novější, ve starším tlačítko není.
function addRefresh(widget) {
  const row = widget.addStack();
  if (typeof row.setAction !== "function") return;
  row.addSpacer();
  const button = row.addStack();
  button.size = new Size(56, 24);
  button.backgroundColor = new Color("#262a32", 0.01); // neviditelné, drží plochu pro prst: úplně průhledná místa iOS ťuknutí neberou
  button.centerAlignContent();
  button.setAction("Obnovit", {id: "refresh"});
  button.addSpacer();
  addArrow(button);
  button.addSpacer(13);
}

function draw({events, offline, problem}) {
  const widget = new ListWidget();
  widget.backgroundColor = BACK;
  widget.setPadding(8, 10, 7, 0); // až ke kraji sahá plocha tlačítka, aby šlo v rohu dobře trefit
  const body = widget.addStack(); // ostatní obsah má vpravo odstup
  body.layoutVertically();
  body.setPadding(0, 0, 0, 8);
  widget.url = OPEN;
  widget.refreshAfterDate = new Date(Date.now() + 15 * 60 * 1000);
  const now = new Date();
  const days = problem ? [] : busyDays(events, now);
  if (problem) addLeft(body, problem, Font.systemFont(11), DIM, 4);
  else if (DESIGN === "mesic") drawMonth(body, days, busyDays(events, now, true), now, offline);
  else if (DESIGN === "seznam") drawAgenda(body, days, now, offline);
  else if (days.length > (PAGE - 1) * DAYS) drawColumns(body, days, offline);
  else addLeft(body, days.length ? "Nic dalšího v plánu" : "Nic v plánu", Font.systemFont(11), DIM);
  widget.addSpacer();
  addRefresh(widget);
  return widget;
}

const widget = draw(await load());
if (config.runsInWidget) Script.setWidget(widget);
else await widget.presentMedium();
Script.complete();
```

</details>

## Settings

They are environment variables and all of them are optional.

| Variable | Meaning |
|---|---|
| `CITY` | Your city, helps to find the right branch or venue. |
| `OWN_HOSTS` | Addresses of your own apps, separated by spaces. Claude must not open them while it searches the web. |
| `EXTRA_CALENDAR` | Id of one more calendar to show, for example one shared with you. The app only reads it. |

The time zone (Europe/Prague), the calendar of public holidays and the categories are written in `app.py`.

## Reading every minute (optional)

Through Claude, the calendar is read every 30 minutes and after each change made in the chat. With your own Google login it is read every minute and without Claude. The login page is in the [todo](https://github.com/kotenjan/todo) app, so put both next to each other and let them share the login:

```sh
mkdir -m 700 google-login      # next to the folders calendar-chat and todo
cp calendar-chat/gmcp.py google-login/
```

Then start both apps again and follow the steps at `/google` of the todo app.

## Bookings from e-mail (optional)

Run `python3 mails.py` in the folder of the app and enter the address and an app password (for Gmail: [create one](https://myaccount.google.com/apppasswords)). The app opens the mailbox read-only and starts with e-mails that come after that. The text of every new e-mail goes to Claude, so connect only a mailbox where you are fine with it.

## Where your data is

Events stay in Google Calendar. Next to the app there are `chat.json` (the last 200 messages), `verdicts.json` and `details.json` (what Claude has already judged and looked up), `mail-login.json` (the app password, readable only by the user the app runs as) and `mail-seen.json`. Git ignores all of them.

## Tests

```sh
for t in test_*.py; do python3 "$t" || break; done
```

They need no network, no Claude and no account.

## Sister apps

[calendar-chat](https://github.com/kotenjan/calendar-chat) · [todo](https://github.com/kotenjan/todo) · [finance](https://github.com/kotenjan/finance) · [recipes](https://github.com/kotenjan/recipes) · [rohlik](https://github.com/kotenjan/rohlik) · [terminal](https://github.com/kotenjan/terminal)
