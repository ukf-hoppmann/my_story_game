# TASK-056 — Regeln für gesicherte Eingabe, Hintergrund-Zug und Zurückspulen anpassen

## State

- Goal/Status: Regeländerungen in den Scopes persistence (Regeln 1–3) und story-turn (Regeln 7–8) freigegeben, auf main und vom Eigentümer bestätigt; abgeschlossen (2026-12-18).
- Next step: Keiner; Umsetzung in `STORY-016` und `STORY-017` ist abgeschlossen.
- Open:
  - Keine (2026-12-17)
- Decided:
  - Regeltext freigegeben (2026-12-17)
  - Anpassung der Interface-Doku zur Persistenz wandert in die umsetzenden Tasks (2026-12-17)
- References: `docs/development/architecture/persistence.md`, `docs/development/architecture/story-turn.md`, Specs von `STORY-016` und `STORY-017`

State confirmed after entry 2026-12-18 — Notizen an den Ist-Stand angepasst (922443ebd3d6)

## 2026-12-17 — Regeltext

### Discussed

- Persistenz-Regel 2 verbot jede Spur eines fehlgeschlagenen Zugs; Regel 3 kannte kein Zurückspulen. Beides stand der gewünschten Variante B und „Ab hier neu erzählen“ entgegen.
- Interface-Doku vorab ändern oder mit dem Code: sie beschreibt den aktuellen Stand, daher mit dem Code.

### Decided

- Eingabe wird vor dem ersten LLM-Aufruf mit Status gespeichert; sonst nichts vor dem Commit; verwaiste pending-Eingaben werden beim Start failed.
- Zurückspulen erzeugt eine neue Revision als Kopie und archiviert Späteres, löscht nichts.
- Hintergrund-Zug mit Statusabfrage, Timeout als eigene Fehlerart; Neu-Erzählen nur aus gespeicherter Eingabe, nur Singleplayer.
- Kriterium „Interface-Doku aktualisiert“ in die umsetzenden Tasks verschoben (Freigabe des Eigentümers mit den Regeln).

## 2026-12-18 — Notizen an den Ist-Stand angepasst

### Discussed

- Kopf nannte noch „Bestätigung durch den Eigentümer“ als nächsten Schritt und die Umsetzung als offen; beides ist erledigt.

### Decided

- Status und nächster Schritt im Kopf korrigiert.
