# STORY-020 — Extraktionsvarianten mit einem Vergleichs-Tool messen

## State

- Goal/Status: Spec steht; Umsetzung noch nicht gestartet. (2026-12-18)
- Next step: Owner prüft die Spec und gibt die Umsetzung frei (Sonnet-Session). (2026-12-18)
- Open:
  - Prompt-Texte der Varianten V1 bis V3 werden bei der Umsetzung entworfen und dem Owner gezeigt. (2026-12-18)
- Decided:
  - Vergleich in einem eigenständigen Tool auf gespeicherten Zügen, nicht im Spiel. (2026-12-18)
  - Welt aus der Datenbank (Basisrevision), Namenserkennung als Backend-Klasse im Tool. (2026-12-18)
  - Textfreie Benchmarks und getrennte Inhaltsdatei. (2026-12-18)
  - Kein Umschalter im Spiel und keine Architekturänderung vor der Entscheidung. (2026-12-18)
- References: TASK-083, TASK-084, TASK-055, STORY-019

State confirmed after entry 2026-12-18 — Anlage (d893e310626b)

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
