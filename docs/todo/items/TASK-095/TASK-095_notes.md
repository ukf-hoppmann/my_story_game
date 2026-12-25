# TASK-095 — Szenen-Fakten beim Szenenwechsel ablaufen lassen

## State

- Goal/Status: Plan und Regeländerung freigegeben, Umsetzung läuft. (2026-12-25)
- Next step: Teil 1 (Datenmodell, Einordnung, Ablaufregel), danach Teil 2 (Prompts, Tools, Doku, Gesamtprüfung), je in einer eigenen Session. (2026-12-25)
- Open: Nichts.
- Decided:
  - Einordnen statt verbieten: momentan, Szene, dauerhaft; Momentanes wird nicht gespeichert (Owner, 2026-12-24)
  - Szenenwechsel = der bisherige Hauptort kommt in den neuen Szenenorten nicht mehr vor (Owner, 2026-12-25)
  - Umsetzung vor dem Testspiel aus `STORY-024` (Owner, 2026-12-25)
  - `story-turn` Regel 4 ergänzt (Owner, 2026-12-25)
- References: STORY-022, STORY-024, TASK-083 (M6), TASK-092, TASK-093, TASK-104

State confirmed after entry 2026-12-25 — Plan freigegeben (754c51d725e4)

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

## 2026-12-25 — Plan freigegeben

### Discussed

- Vorgelegt wurden fünf Schritte: Lebensdauer speichern, Einordnung durch das Modell, Ablauf beim Szenenwechsel, Prompts, Abschluss mit Tools und Doku. Nicht enthalten sind eine Anzeige der Stufe in der Weltansicht und eine Messung mit echtem Modell; Letztere kommt mit dem Testspiel (`TASK-104`).

### Decided

- Plan, Vorgaben und Ergänzung von `story-turn` Regel 4 sind freigegeben; die Regel ist eingetragen (Owner, 2026-12-25).
- Umsetzung in neuen Sessions mit Sonnet (Owner, 2026-12-25). Aufteilung in zwei Teile nacheinander, weil sie auf demselben Branch aufeinander aufbauen.

### Open

- Nichts.
