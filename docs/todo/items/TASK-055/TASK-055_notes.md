# TASK-055 — Spezialisierte WorldState-Extraktion (mehrere fokussierte Aufrufe)

## State

- Goal/Status: Umgesetzt und mit Test-Doppeln geprüft; noch nicht mit einem echten Modell. (2026-12-21)
- Next step: Owner spielt Züge und misst V0 gegen V4 im Vergleichs-Tool. (2026-12-21)
- Open:
  - Gewinn und Qualität mit dem Extraktionsmodell sind nicht gemessen; ob 3 der Standard bleibt. (2026-12-21)
  - Die Fehlermeldung an den Spieler nennt den gescheiterten Teil nicht, nur das Log. (2026-12-21)
- Decided:
  - Aufteilung nach Fragen: Entitäten, Beziehungen und Szene, Fakten. (2026-12-21)
  - Anzahl flexibel, Standard 3. (2026-12-21)
  - Regeländerungen `prompt-profile` 4 und `llm-integration` §6 freigegeben. (2026-12-21)
  - Je gescheitertem Teil genau eine Wiederholung. (2026-12-21)
- References: Spec TASK-055_spec.md; TASK-083, STORY-020

State confirmed after entry 2026-12-21 — Umsetzung (d8c5804c9621)

## 2026-12-21 — Aufteilung und Messung

### Discussed

- Aufteilen in 2 Stufen (erst Entitäten, dann Rest): Verweise sicher, aber nur 2 Aufrufe gleichzeitig. Verworfen zugunsten von 3 gleichzeitigen Aufrufen mit Namensauflösung; Nachteil: Ein abweichend benannter Eintrag wird verworfen.
- Aufteilen nach Entitätsart (Figuren, Gegenstände, Orte): verworfen, weil Beziehungen die Arten verbinden.
- Beliebiges N: Mehr als 3 würde Zusammengehöriges trennen. 1 bis 3 als Gruppen der drei Teile.
- Messung des Owners (`tools/llm_parallel_bench.py`, `gemma-4-e4b`, 1800 Token Eingabe): `load` 2,31-fach bei 3, 1,78-fach bei 4; `split` 1,63-fach bei 3. Eingaben werden offenbar nacheinander gelesen (rund 2 s je Aufruf). Zweiter Durchgang unvollständig.

### Decided

- Der Owner will die Aufteilung auf N mit Standard 3 und hat die Spec beauftragt.

### Open

- Regeländerungen, Wiederholung je Teil, Messung mit dem Extraktionsmodell.

## 2026-12-21 — Freigabe der Regeln und der Wiederholung

### Decided

- Der Owner hat beide Regeländerungen und die eine Wiederholung je Teil freigegeben. Offen from 2026-12-21 (Regeländerungen, Wiederholung je Teil) resolved.

### Open

- Umsetzung noch nicht freigegeben; Messung mit dem Extraktionsmodell.

## 2026-12-21 — Umsetzung

### Discussed

- Umgesetzt nach Spec: `PART_GROUPS`, `MergeExtractionParts`, Teil-Schemata, `[extraction] parts`, Variante V4 im Vergleichs-Tool.
- Abweichung von der Spec: Den gescheiterten Teil nennen nur die Logzeilen, nicht die Fehlermeldung des Zugs.
- Tests: Backend 1546 bestanden, 115 übersprungen (PostgreSQL ohne DSN), Tools 176 bestanden. Der bekannte wacklige Test `test_a_rejected_local_reference_logs_area_and_shape_only` schlug in einem Lauf fehl.

### Open

- Messung und Spieltest mit echtem Modell durch den Owner.

