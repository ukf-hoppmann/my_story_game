# TASK-095 — Szenen-Fakten beim Szenenwechsel ablaufen lassen

## State

- Goal/Status: Regeln geklärt, Plan liegt dem Owner zur Freigabe vor; nichts umgesetzt. (2026-12-25)
- Next step: Freigabe des Plans samt Ergänzung von `story-turn` Regel 4 einholen, dann umsetzen. (2026-12-25)
- Open:
  - Ergänzung von `story-turn` Regel 4 (Momentanes verwerfen, Ablauf beim Szenenwechsel); braucht Freigabe des Owners (2026-12-25)
- Decided:
  - Einordnen statt verbieten: momentan, Szene, dauerhaft; Momentanes wird nicht gespeichert (Owner, 2026-12-24)
  - Szenenwechsel = der bisherige Hauptort kommt in den neuen Szenenorten nicht mehr vor (Owner, 2026-12-25)
  - Umsetzung vor dem Testspiel aus `STORY-024` (Owner, 2026-12-25)
- References: STORY-022, STORY-024, TASK-083 (M6), TASK-092, TASK-093, TASK-104

State confirmed after entry 2026-12-25 — Szenenwechsel, Zeitpunkt und Vorgaben (f7aa7984ade8)

## 2026-12-24 — Dritte Stufe „momentan“

### Discussed

- Aus `TASK-083` (M6): Verbote im Prompt wirken beim kleinen Modell nicht ausreichend. Annahme: Es ordnet zuverlässiger ein, als es weglässt. Ein Pflichtfeld je Fakt gibt Belanglosem einen Platz, den die Anwendung dann verwirft.
- Das passt zur hier schon geplanten Lebensdauer; statt eines eigenen Tasks sind Ziel und Kriterium 2 erweitert.
- Die Annahme ist nicht gemessen und gehört in das Vergleichs-Tool.

### Decided

- Die drei Stufen „fest, langsam, momentan“ hat der Owner für Figuren bestätigt (`TASK-079`); für Fakten gelten hier momentan, Szene und dauerhaft.

### Open

- Siehe Kopf.

## 2026-12-25 — Szenenwechsel, Zeitpunkt und Vorgaben

### Discussed

- Wann eine Szene als gewechselt gilt. (a) Der bisherige Hauptort kommt nicht mehr vor: unempfindlich gegen andere Reihenfolge und zusätzliche Nebenorte, erkennt aber keine Zeitsprünge am selben Ort. (b) Jede Änderung der Ortsliste: räumt schneller auf, löscht aber auch, wenn das Modell die Orte nur anders aufzählt. (c) Das Modell meldet den Wechsel: erkennt Zeitsprünge, ist beim kleinen Modell unsicher und widerspricht der festen Regel. Empfehlung war (a).
- Zeitpunkt: In `STORY-022` stand „nach dem Testspiel“. Vorher umgesetzt zeigt das Testspiel (`TASK-104`) die Wirkung gleich mit; nachher zeigte es `STORY-024` allein. Empfehlung war vorher.
- Als Vorgaben genannt, ohne Einwand des Owners; sie gehen mit dem Plan zur Freigabe: Fakten vom Spielstart und vorhandene Fakten gelten als dauerhaft. Ein Szenen-Fakt aus dem Zug des Wechsels gehört zur neuen Szene. Bei Rückkehr an den Ort leben alte Szenen-Fakten nicht wieder auf. Zustände von Figuren bekommen hier keine Lebensdauer; das passt zum Steckbrief in `STORY-024`.

### Decided

- Szenenwechsel nach (a) (Owner, 2026-12-25).
- Umsetzung vor dem Testspiel (Owner, 2026-12-25).

### Open

- Freigabe des Plans und der Regeländerung.
