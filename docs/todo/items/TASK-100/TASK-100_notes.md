# TASK-100 — „Gibt es das schon?“

## State

- Goal/Status: Umgesetzt, geprüft und auf `claude/quirky-maxwell-675v62` zusammengeführt; noch nicht in `main`, ohne echten Modelllauf. (2026-12-25)
- Next step: Merge nach `main` nach Freigabe; danach Testspiel (`TASK-104`) mit leerer Datenbank. (2026-12-25)
- Open:
  - Wirkung mit echtem Modell ist nicht gemessen (LM Studio nur beim Owner). (2026-12-25)
  - Was passiert, wenn derselbe Vorschlag einen Gegenstand verbraucht und einen gleichnamigen neu anlegt, ist weiter offen (siehe `TASK-098`); über `same_as` gilt dasselbe (2026-12-25)
- Decided:
  - Vergleichs-Tool: V1 bis V3 bekommen `same_as` über das gemeinsame Schema `turn_changes`, keine zweite Schemavariante, Prompts unverändert. Der Auftrag nahm ein eigenes Antwortformat an; die prüfende Session hat das korrigiert (2026-12-25)
  - Gültigkeit von `same_as` prüft die Umleitung gegen die Handles des Registers, getrennt von den `local_ref` (2026-12-25)
  - Analyselog: `same_as_state` (`none`, `valid`, `unknown`, `wrong_kind`) und `same_as` nur bei `valid` (2026-12-25)
- References: Spec TASK-100_spec.md; STORY-024, TASK-098, TASK-099

State confirmed after entry 2026-12-25 — Prüfung und Gesamtprüfung von Schritt 1 (f35736695d29)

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

## 2026-12-25 — Prüfung und Gesamtprüfung von Schritt 1

### Discussed

- Code gegen Spec und `story-turn` Regel 4 gelesen. Gesamter Stand: Backend 1688 bestanden, 115 übersprungen; Tools 183 bestanden; Persistenztests gegen ein temporäres PostgreSQL 16: 103 bestanden. Der zufällig fehlschlagende Test besteht 25-mal hintereinander.
- Geloggte Antworten des ausgewerteten Spiels ohne Modell: 7 statt 9 neue Einträge, unverändert gegenüber `TASK-098`, weil die alten Antworten kein `same_as` enthalten.
- Gedankenversuch: Markiert das Modell jede neu angelegte Lampe richtig, bleiben 2 von 9 neuen Einträgen übrig, und am Ende gibt es 10 statt 16 aktive Einträge. Das ist die Obergrenze, keine Messung; wie oft das Modell richtig markiert, zeigt `same_as_state` im Analyselog des Testspiels.

### Open

- Siehe Kopf.
