# STORY-020 — Extraktionsvarianten mit einem Vergleichs-Tool messen

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt. (2026-12-26)
- Next step: Keiner. (2026-12-26)
- Open: Nichts; ein Vergleich V0 gegen V4 wurde nicht gemessen. (2026-12-26)
- Decided:
  - Abschluss bestätigt; geteilte Extraktion und Register sind die Varianten im Spiel (Owner, 2026-12-26)
  - Vergleich in einem eigenständigen Tool auf gespeicherten Zügen, nicht im Spiel. (2026-12-18)
  - Welt aus der Datenbank (Basisrevision), Namenserkennung als Backend-Klasse im Tool. (2026-12-18)
  - Textfreie Benchmarks und getrennte Inhaltsdatei. (2026-12-18)
  - Kein Umschalter im Spiel und keine Architekturänderung vor der Entscheidung. (2026-12-18)
- References: TASK-083, TASK-084, TASK-055, STORY-019, TASK-087, TASK-088, TASK-089, TASK-099

State confirmed after entry 2026-12-26 — Backlog bereinigt (dd3741b7fc84)

## 2026-12-18 — Anlage

### Discussed

- Owner fragt, ob beide Ansätze parallel einstellbar sind; Antwort: im Spiel erst nach Regeländerung, zum Vergleich besser ein Tool mit gleicher Eingabe.
- Owner schlägt das Nachschlagewerk vor (Register statt ganzer Welt, Treffer nachladen); daraus Variante V3.
- Owner will alles parallel zum Spiel testen, ohne Text loggen, alle wichtigen Benchmarks ziehen und dann entscheiden.

## 2026-12-18 – Erster echter Lauf (Owner, 1 Zug, 1 Wiederholung)

Zug `71c6af0b/0655796c`, Basisrevision 24 (geschätzt, Weltausschnitt stimmt mit dem Log überein), Erzählung 1140 Zeichen. Die Welt ist klein: 10 Entitäten, 12 Beziehungen, 20 Fakten, 6 Namenstreffer. Der Zuschnitt von V2/V3 hat hier also nichts weggenommen (0 Einträge nur als Namensliste).

| Variante | Ergebnis | Dauer | Denk-Token |
|---|---|---|---|
| V0 | gültig, angenommen, 14 Änderungen | 466 s | 9263 |
| V1 | gültig, angenommen, 15 Änderungen; mit V0: 13 gleich, 1 nur V1 (removed_fact), 0 nur V0 | 410 s | 6965 |
| V2 | Abbruch nach 600 s (Wartezeit aus `llm.toml`), > ca. 12 000 Token erzeugt | 600 s | – |
| V3 | Schritt 1: 7 Ereignisse, 8 Handles, 0 unbekannt; Prompt 913, Denken 4528, 268 s. Schritt 2: Abbruch nach 600 s | 868 s | 4528 + ? |

Beobachtungen:
- V1 spart rund 25 % Denken bei gleichem Ergebnis wie V0, bei n = 1.
- V2 bekam praktisch dieselbe Welt wie V1 und lief trotzdem in die Zeitgrenze. Ursache offen: Streuung oder der Zusatztext.
- Keine Spiel-Referenz für diesen Zug. Der Grund wird ab `v0.5.3` von `run` ausgegeben.
- Folge: `--timeout` (v0.5.3). Nächster Lauf: V2,V3 mit `--timeout 1800 --max-tokens 20000`, danach mehrere Züge und Wiederholungen.

## 2026-12-18 – Zweiter Zugversuch `7d50aa60` (736 Zeichen), mit und ohne Denken

Gleiche Eingabe wie `508863c8`, im Spiel neu erzeugt und **nie festgeschrieben**, daher keine Spiel-Referenz. n = 1.

| Variante | mit Denken (`--max-tokens 20000 --timeout 1800`) | ohne Denken (in LM Studio aus) |
|---|---|---|
| V0 | – (nicht gemessen) | 87 s, 24 Änderungen, angenommen |
| V1 | – | 108 s, 26 Änderungen, abgelehnt (`possesses_source_not_actor`, vgl. TASK-081); mit V0 o. D.: 18 gleich / 7 / 5 |
| V2 | 329 s, Denken 5333, 14 Änderungen, angenommen | 51 s, 15 Änderungen, angenommen; mit V0 o. D.: 12 / 2 / 11 |
| V3 | 800 s, Denken 15426 (Schritt 1: 211 s/4212; Schritt 2: 588 s/11214), 14 Änderungen, angenommen | 99 s (24 s + 75 s), 13 Änderungen, abgelehnt (`located_in_duplicate`); mit V0 o. D.: 8 / 4 / 15 |

Beobachtungen:
- V2 mit Denken ist die bislang schnellste gültige Variante mit Denken. Auf `508863c8` lief sie aber in die 600-s-Grenze; Streuung oder Abhängigkeit von der Erzählung ist offen.
- V3: Der kleine Schritt 2 (Prompt ca. 2.7k Token) denkt trotzdem 11k Token. Die Zweistufigkeit spart so kein Denken; Schritt 2 müsste anders gestellt werden.
- V3 Schritt 1 mit Denken findet 9 Ereignisse (4 neu), ohne Denken 6 (0 neu); unbekannte Handles in beiden Fällen 0.
- Ohne Denken ist V0 deutlich „übereifrig“: 24 statt etwa 14 Änderungen, viele Aktualisierungen und entfernte Beziehungen.
- Ohne Referenz lässt sich „richtig“ nicht beurteilen. Nötig sind festgeschriebene Züge (neu gespielt, mit `base_revision` im Log) und ein Vergleich über Dateien hinweg (ohne Denken gegen mit Denken).

## 2026-12-26 — Backlog bereinigt

### Discussed

- Das Tool ist mit `TASK-087` bis `TASK-089` fertig. Der bisherige Kopf („Umsetzung noch nicht gestartet“) war veraltet.
- Kriterium 4 (Entscheidung des Owners): Ins Spiel kamen die geteilte Extraktion in drei Aufrufen (`TASK-055`) und das Register aller Einträge (`TASK-099`).
- Open from 2026-12-18 (Prompt-Texte der Varianten) resolved: mit den Tasks entworfen.

### Decided

- Die Story wird abgeschlossen; drei Aufrufe bleiben Standard (Owner).

### Open

- Nichts. Die Zählung von Dubletten im Tool (`TASK-097`) ist abgelehnt.
