# TASK-100 — „Gibt es das schon?“

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt, in `main` (Backend 0.6.4). (2026-12-26)
- Next step: Umleitungen im zweiten Testspiel ansehen (`TASK-104`). (2026-12-26)
- Open:
  - Wirkung mit echtem Modell ist nicht gemessen (LM Studio nur beim Owner). (2026-12-25)
- Decided:
  - Vergleichs-Tool: V1 bis V3 bekommen `same_as` über das gemeinsame Schema `turn_changes`, keine zweite Schemavariante, Prompts unverändert. Der Auftrag nahm ein eigenes Antwortformat an; die prüfende Session hat das korrigiert (2026-12-25)
  - Gültigkeit von `same_as` prüft die Umleitung gegen die Handles des Registers, getrennt von den `local_ref` (2026-12-25)
  - Analyselog: `same_as_state` (`none`, `valid`, `unknown`, `wrong_kind`) und `same_as` nur bei `valid` (2026-12-25)
- References: Spec TASK-100_spec.md; STORY-024, TASK-098, TASK-099

State confirmed after entry 2026-12-26 — Abgeschlossen (9fac7fe08c0e)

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

## 2026-12-26 — Abgeschlossen

### Discussed

- Der Owner bestätigt alle wartenden Einträge vor dem zweiten Testspiel. Was nur ein echtes Modell zeigt, wird in `TASK-104` bewertet.
- Der offene Punkt zum verbrauchten und gleichnamigen neuen Gegenstand ist erledigt: Mit `TASK-102` wird der neue angelegt, auch bei `same_as`; ein Test deckt beides ab.

### Decided

- Abgeschlossen (Owner, 2026-12-26).

### Open

- Siehe Kopf.
