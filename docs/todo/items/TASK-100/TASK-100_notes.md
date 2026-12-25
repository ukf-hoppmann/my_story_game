# TASK-100 — „Gibt es das schon?“

## State

- Goal/Status: Umgesetzt auf `claude/task-100-same-as`; noch nicht geprüft und ohne echten Modelllauf. (2026-12-25)
- Next step: Prüfen und zusammenführen; danach Testspiel (`TASK-104`) mit leerer Datenbank. (2026-12-25)
- Open:
  - Vergleichs-Tool: Laut Auftrag sollten V1 bis V3 `same_as` nicht bekommen. Sie nutzen aber das Antwortschema `turn_changes` des Spiels und bekommen das Feld dadurch; ihre Prompts erklären es nicht. Ob sie eine eigene Schemavariante brauchen, ist zu entscheiden (2026-12-25)
  - Wirkung mit echtem Modell ist nicht gemessen (LM Studio nur beim Owner). (2026-12-25)
  - Was passiert, wenn derselbe Vorschlag einen Gegenstand verbraucht und einen gleichnamigen neu anlegt, ist weiter offen (siehe `TASK-098`); über `same_as` gilt dasselbe (2026-12-25)
- Decided:
  - Gültigkeit von `same_as` prüft die Umleitung gegen die Handles des Registers, getrennt von den `local_ref` (2026-12-25)
  - Analyselog: `same_as_state` (`none`, `valid`, `unknown`, `wrong_kind`) und `same_as` nur bei `valid` (2026-12-25)
- References: Spec TASK-100_spec.md; STORY-024, TASK-098, TASK-099

## 2026-12-25 — Umsetzung

### Discussed

- `same_as` steht im Antwortschema nach `label`, in `CandidateEntity` und als Grund `DropCause.SAME_AS` in der Umleitung.
- Vorhandene Modellantworten in Tests um das neue Pflichtfeld ergänzt.
- Zusätzlich zu den Dokumenten der Spec ist `docs/techdocs/architecture.md` angepasst, weil es die Umleitung nur über den Namen beschrieb.
- Der zufällige Fehlschlag von `test_a_rejected_local_reference_logs_area_and_shape_only` ist behoben (`content_id` ausgenommen).
- Ergebnis: Backend 1688 bestanden, 115 übersprungen (PostgreSQL); Tools 183 bestanden.

### Decided

- Umsetzung nach Spec; Freigabe durch den Owner (siehe `STORY-024`).

### Open

- Siehe Kopf.
