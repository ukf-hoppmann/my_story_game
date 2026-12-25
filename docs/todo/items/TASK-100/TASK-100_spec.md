# TASK-100 — Spezifikation: „Gibt es das schon?“

## Ziel

Das Modell gibt bei jeder neuen Entität an, ob sie einem Eintrag des Registers
entspricht. So wird auch eine Dublette mit anderem Namen erkannt. Verbindlich ist
`story-turn` Regel 4.

Anlass: Im ausgewerteten Spiel legte das Modell zwei Figuren doppelt an und
schrieb in deren Beschreibung selbst, dass es die vorhandenen sind. Es hatte im
Antwortformat keine andere Möglichkeit.

## Voraussetzung

`TASK-098` (Umleitung) und `TASK-099` (Register) sind im selben Stand.

## Verhalten

**Antwortschema** (`turn_extraction_wire.py`): `same_as` in `_WireNewEntity`,
direkt nach `label`, Pflichtfeld, Handle oder `null`. Direkt nach dem Namen, weil
das Modell dann etwas Benanntes vergleicht. Die Beschreibung des Felds sagt:
Handle des Registereintrags, der dasselbe bezeichnet, auch unter anderem Namen;
sonst `null`.

**Vertrag:** `CandidateEntity` bekommt `same_as: str | None = None`; leere
Angaben werden `None`. Die Initial-Extraktion setzt es nie.

**Freigabe** (Modul aus `TASK-098`), je neuer Entität:

1. Namensvergleich wie bisher, Grund `duplicate_name`.
2. Sonst `same_as`: gültig, wenn das Handle zu einer aktiven Entität gleicher
   Art gehört (`character` und `creature` gelten als gleich). Umleiten wie beim
   Namen, neuer Grund `DropCause.SAME_AS = "same_as"`.
3. Sonst bleibt sie neu.

- Der Name geht vor, weil er sicherer ist als die Angabe des Modells.
- Die Besitz-Ausnahme für Gegenstände gilt nur beim Namen. Nennt das Modell
  ausdrücklich das Handle, wird umgeleitet.
- Ungültige Angaben verwerfen nichts, sie werden nur gezählt.

**Analyselog:** `proposal_item` für `new_entities` bekommt den Zustand von
`same_as` (keine Angabe, gültig, unbekannt, falsche Art) und bei gültig das
Handle. Keine Namen. So zeigt das Testspiel, wie oft das Modell richtig liegt.

**Prompts:** `worldstate_extraction` und `worldstate_extraction_entities` in
`1.toml` und allen `sets/*.toml`, wortgleich: Feld kurz erklären, ein erfundenes
Beispiel (anderer Name, derselbe Gegenstand), und der Hinweis, dass etwas
wirklich Neues `null` bekommt.

**Beschriftung:** neuer Grund in `tools/content_log_glossary.py` und
`tools/content_log_overview.py`.

## Tests

- Erst der Test, dann der Code.
- Treffer mit anderem Namen, `null`, leere Angabe, unbekanntes Handle, Handle
  einer Beziehung, falsche Art, stillgelegter Eintrag.
- Name und `same_as` zeigen auf Verschiedenes: Der Name gewinnt.
- Gegenstand mit anderem Besitzer: über den Namen neu, über `same_as` umgeleitet.
- Der neue Name wird Alias der vorhandenen.
- Geteilte Extraktion: Beziehung und Fakt eines anderen Aufrufs, die die neue
  Entität beim Namen nennen, landen bei der vorhandenen.
- Schema: Reihenfolge und Pflichtfeld, mit und ohne Belege.
- Log: beide Gründe unterscheidbar, kein Name.

## Dokumentation

`catalog-application.md`, `docs/development/interfaces/llm-integration.md`,
`docs/techdocs/operations/logging.md`, jeweils nur betroffene Stellen.
