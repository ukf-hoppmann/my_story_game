# TASK-095 — Szenen-Fakten beim Szenenwechsel ablaufen lassen

## State

- Goal/Status: Um die Einordnung „momentan“ erweitert; nichts umgesetzt. (2026-12-24)
- Next step: Schemafeld und Regeländerung planen, wenn der Task an der Reihe ist. (2026-12-24)
- Open:
  - Bekommen auch Zustände von Figuren eine Lebensdauer? Sie enthalten heute oft Körperhaltungen. (2026-12-24)
  - Ergänzung von `story-turn` Regel 4 für das Verwerfen von Momentanem; braucht Freigabe des Owners (2026-12-24)
- Decided:
  - Einordnen statt verbieten: momentan, Szene, dauerhaft; Momentanes wird nicht gespeichert (Owner, 2026-12-24)
- References: STORY-022, TASK-083 (M6), TASK-092, TASK-093

State confirmed after entry 2026-12-24 — Dritte Stufe „momentan“ (014e607b06d2)

## 2026-12-24 — Dritte Stufe „momentan“

### Discussed

- Aus `TASK-083` (M6): Verbote im Prompt wirken beim kleinen Modell nicht ausreichend. Annahme: Es ordnet zuverlässiger ein, als es weglässt. Ein Pflichtfeld je Fakt gibt Belanglosem einen Platz, den die Anwendung dann verwirft.
- Das passt zur hier schon geplanten Lebensdauer; statt eines eigenen Tasks sind Ziel und Kriterium 2 erweitert.
- Die Annahme ist nicht gemessen und gehört in das Vergleichs-Tool.

### Decided

- Die drei Stufen „fest, langsam, momentan“ hat der Owner für Figuren bestätigt (`TASK-079`); für Fakten gelten hier momentan, Szene und dauerhaft.

### Open

- Siehe Kopf.
