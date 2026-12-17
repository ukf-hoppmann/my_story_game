# NEW-regeln-zugsicherung — Regeln für gesicherte Eingabe, Hintergrund-Zug und Zurückspulen anpassen

## State

- Goal/Status: Regeländerungen in den Scopes persistence (Regeln 1–3) und story-turn (Regeln 7–8) freigegeben und auf main.
- Next step: Bestätigung durch den Eigentümer; Umsetzung in `NEW-hintergrundzug` und `NEW-neu-erzaehlen`.
- Open:
  - Keine (2026-12-17)
- Decided:
  - Regeltext freigegeben (2026-12-17)
  - Anpassung der Interface-Doku zur Persistenz wandert in die umsetzenden Tasks (2026-12-17)
- References: `docs/development/architecture/persistence.md`, `docs/development/architecture/story-turn.md`, Specs von `NEW-hintergrundzug` und `NEW-neu-erzaehlen`

State confirmed after entry 2026-12-17 — Regeltext (967c9aba676a)

## 2026-12-17 — Regeltext

### Discussed

- Persistenz-Regel 2 verbot jede Spur eines fehlgeschlagenen Zugs; Regel 3 kannte kein Zurückspulen. Beides stand der gewünschten Variante B und „Ab hier neu erzählen“ entgegen.
- Interface-Doku vorab ändern oder mit dem Code: sie beschreibt den aktuellen Stand, daher mit dem Code.

### Decided

- Eingabe wird vor dem ersten LLM-Aufruf mit Status gespeichert; sonst nichts vor dem Commit; verwaiste pending-Eingaben werden beim Start failed.
- Zurückspulen erzeugt eine neue Revision als Kopie und archiviert Späteres, löscht nichts.
- Hintergrund-Zug mit Statusabfrage, Timeout als eigene Fehlerart; Neu-Erzählen nur aus gespeicherter Eingabe, nur Singleplayer.
- Kriterium „Interface-Doku aktualisiert“ in die umsetzenden Tasks verschoben (Freigabe des Eigentümers mit den Regeln).

### Open

- Keine.
