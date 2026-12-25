# TASK-095 — Szenen-Fakten beim Szenenwechsel ablaufen lassen

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt, in `main`. (2026-12-25)
- Next step: Wirkung im Testspiel `TASK-104` ansehen. (2026-12-25)
- Open:
  - Wirkung mit einem echten Modell nicht gemessen; kommt mit `TASK-104`. (2026-12-25)
  - Ein Szenen-Fakt an einer stillgelegten Entität läuft beim Szenenwechsel nicht ab und wäre nach deren Reaktivierung wieder aktiv. (2026-12-25)
- Decided:
  - Einordnen statt verbieten: momentan, Szene, dauerhaft; Momentanes wird nicht gespeichert (Owner, 2026-12-24)
  - Szenenwechsel = der bisherige Hauptort kommt in den neuen Szenenorten nicht mehr vor (Owner, 2026-12-25)
  - Umsetzung vor dem Testspiel aus `STORY-024` (Owner, 2026-12-25)
  - `story-turn` Regel 4 ergänzt (Owner, 2026-12-25)
- References: STORY-022, STORY-024, TASK-083 (M6), TASK-092, TASK-093, TASK-104

State confirmed after entry 2026-12-25 — Abgeschlossen (1e21f13ab9fd)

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

## 2026-12-25 — Teil 1 umgesetzt

### Discussed

- Umgesetzt in drei Commits: `FactLifetime` samt Migration `019_world_fact_lifetime.sql` und API-Feld; Pflichtfeld `lifetime` (`momentan`, `szene`, `dauerhaft`) im Zug-Schema mit `CandidateLifetime` und Verwerfen über `momentary_fact`; Policy `SceneFactExpiryPolicy`, deren `DeactivateFact`-Operationen nur im `ApprovedChangeSet` stehen, nicht im Vorschlag und nicht in der Zählung.
- Die Policy nimmt nur `active_facts`: Ein Szenen-Fakt an einer stillgelegten Entität wird nicht zusätzlich stillgelegt.
- Die Prompt-Texte nennen die Lebensdauer noch nicht; das Schema verlangt sie bereits. Kein Lauf mit echtem Modell.
- Außerhalb des Tasks aufgefallen: `test_a_rejected_local_reference_logs_area_and_shape_only` schlägt gelegentlich fehl, weil die zufällige `content_id` das Handle `e1` enthalten kann. Nicht geändert.

### Decided

- Nichts Neues.

### Open

- Teil 2.

## 2026-12-25 — Teil 2 umgesetzt

### Discussed

- Die Zug-Prompts (`worldstate_extraction`, `worldstate_extraction_facts`) in den sechs aktiven Prompt-Dateien lassen Fakten nach Lebensdauer einordnen; ein Test gleicht die drei Wörter mit dem Wire-Schema ab. Initial-Extraktion und `others/` sind unverändert.
- `tools/extraction_bench` führt neue Fakten als `fact`, `fact_scene` oder `fact_momentary`. Abgelaufene Szenen-Fakten zählen nicht als Entfernung. Andere Tools brauchten keine Anpassung.
- Der sporadisch fehlschlagende Test vergleicht ohne die zufällige `content_id`; dasselbe Muster mit `e99` im Nachbartest ist mit behoben. 50 Läufe beider Tests grün.
- Techdocs, `docs/tools/extraction-bench.md` und die Interface-Docs (`domain-model.md`, `http-api.md`) sind angepasst.
- Tests: Backend mit PostgreSQL 16 1696 bestanden, 10 übersprungen (Live-LM-Studio); Tools 185 bestanden; Frontend `tsc -b` fehlerfrei, Vitest 322 bestanden.
- Abgleich mit den Abschlusskriterien: 1 bis 4 sind erfüllt, soweit Tests das zeigen.

### Decided

- Nichts Neues.

### Open

- Wirkung mit einem echten Modell nicht gemessen (`TASK-104`).
- Ein Szenen-Fakt an einer stillgelegten Entität läuft beim Szenenwechsel nicht ab und wäre nach deren Reaktivierung wieder aktiv.

## 2026-12-25 — Durchsicht beider Teile

### Discussed

- Beide Teile gegen Plan, Regel 4 und Abschlusskriterien durchgesehen; keine Abweichungen. Die Prompt-Aufgaben sind in allen sechs Dateien gleich.
- Eigener Testlauf auf a0598f7: Backend mit PostgreSQL 16 1696 bestanden, 10 übersprungen (Live-LM-Studio); Tools 185 bestanden; Frontend `tsc -b` und Vitest fehlerfrei.

### Decided

- Status auf „Awaiting confirmation“ gesetzt.

### Open

- Siehe Kopf.

## 2026-12-25 — Abgeschlossen

### Discussed

- Ergebnis und offene Punkte dem Owner vorgelegt.

### Decided

- Abgeschlossen und Merge auf `main` (Owner, 2026-12-25).

### Open

- Siehe Kopf.
