# TASK-056 — Regeln für gesicherte Eingabe, Hintergrund-Zug und Zurückspulen anpassen

## State

- Goal/Status: Abgeschlossen, vom Owner am 2026-12-17 bestätigt; Regeländerungen in den Scopes persistence (Regeln 1–3) und story-turn (Regeln 7–8) gelten und sind umgesetzt. (2026-12-25)
- Next step: Keiner. (2026-12-25)
- Open: Keine.
- Decided:
  - Regeltext freigegeben (2026-12-17)
  - Anpassung der Interface-Doku zur Persistenz wandert in die umsetzenden Tasks (2026-12-17)
- References: `docs/development/architecture/persistence.md`, `docs/development/architecture/story-turn.md`, Specs von `STORY-016` und `STORY-017`

State confirmed after entry 2026-12-25 — Notizen an den Ist-Stand angepasst (de8989a017bb)

## 2026-12-17 — Regeltext

### Discussed

- Persistenz-Regel 2 verbot jede Spur eines fehlgeschlagenen Zugs; Regel 3 kannte kein Zurückspulen. Beides stand der gewünschten Variante B und „Ab hier neu erzählen“ entgegen.
- Interface-Doku vorab ändern oder mit dem Code: sie beschreibt den aktuellen Stand, daher mit dem Code.

### Decided

- Eingabe wird vor dem ersten LLM-Aufruf mit Status gespeichert; sonst nichts vor dem Commit; verwaiste pending-Eingaben werden beim Start failed.
- Zurückspulen erzeugt eine neue Revision als Kopie und archiviert Späteres, löscht nichts.
- Hintergrund-Zug mit Statusabfrage, Timeout als eigene Fehlerart; Neu-Erzählen nur aus gespeicherter Eingabe, nur Singleplayer.
- Kriterium „Interface-Doku aktualisiert“ in die umsetzenden Tasks verschoben (Freigabe des Eigentümers mit den Regeln).

## 2026-12-25 — Notizen an den Ist-Stand angepasst

### Discussed

- Der Kopf nannte Bestätigung und Umsetzung noch als nächsten Schritt; `STORY-016` und `STORY-017` sind abgeschlossen.
- Regelnummern geprüft, sie stimmen noch. Dazugekommen ist persistence Regel 4 (letzte Fortsetzungsvorschläge, `TASK-073`).
- Abgeglichen mit dem Code von Backend 0.6.10 und Frontend 0.6.4. An diesem Stand: Backend 2084 Tests mit PostgreSQL bestanden, 10 übersprungen (Live-LM-Studio); Frontend 345 Tests bestanden, `tsc -b` ohne Fehler. Kein echtes Modell, kein echtes Modal, kein Browser-Lauf.

### Decided

- Kopf an Archiv und Code angeglichen; frühere Einträge bleiben unverändert.
