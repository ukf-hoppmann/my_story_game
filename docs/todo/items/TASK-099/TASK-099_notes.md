# TASK-099 — Weltausschnitt der Extraktion nach der Erzählung, mit Register

## State

- Goal/Status: Umgesetzt und mit Tests ohne Modell belegt, auf `claude/task-099-register`; nicht geprüft, nicht gemergt, ohne echten Modelllauf. (2026-12-25)
- Next step: Prüfen und nach `main` mergen; danach Testspiel (`TASK-104`) mit leerer Datenbank. (2026-12-25)
- Open:
  - Wirkung auf doppelte Einträge ist nicht gemessen (LM Studio nur beim Owner). (2026-12-25)
  - Vergleichs-Tool: V3 kann zu Einträgen ohne Einzelheiten nichts mehr nachschlagen; ob V3 so bleibt. (2026-12-25)
- Decided:
  - Die Höchstzahl der Einträge mit Einzelheiten (15) gilt auch für Spielerfigur und Schauplatz; sie stehen im Rang vorn. (2026-12-25)
  - `--app-config` des Vergleichs-Tools entfällt; es diente nur der bisherigen Kontextauswahl. (2026-12-25)
- References: Spec TASK-099_spec.md; STORY-024, TASK-098, TASK-100

State confirmed after entry 2026-12-25 — Umsetzung

## 2026-12-25 — Umsetzung

### Discussed

- Neu: `SelectExtractionExcerpt` mit Hauptwort-Treffer und `ExtractionExcerptLimits`; `extraction_projection` rendert `[register]`; `ExtractStoryTurnChanges` wählt den Ausschnitt selbst.
- Das Vergleichs-Tool bildet denselben Ausschnitt. Bei V2 und V3 ersetzt die eigene Namensliste das Register. Weil der Ausschnitt nur noch zu Ausgangspunkten und Nachbarn Einzelheiten hat, kann das Nachschlagen von V3 andere genannte Einträge nur als Namen zeigen. Alternative wäre ein eigener, breiterer Ausschnitt für V3; nicht gebaut, weil die Spec auf `extraction_projection` aufbaut.
- „Außerhalb des Ausschnitts“ zählt im Tool jetzt bei allen Varianten auch Einträge, die nur als Name sichtbar sind.
- `matched_outside_context` und `same_name_outside_context` im Analyselog treffen bei aktiven Einträgen nur noch zu, wenn das Register gekürzt ist.
- Test `test_a_rejected_local_reference_logs_area_and_shape_only` schlägt selten zufällig fehl (`e1` kann in der zufälligen `content_id` stehen); bestand vorher, nicht geändert.
- Tests: Backend 1604 bestanden, 115 übersprungen (PostgreSQL); Tools 183 bestanden.

### Decided

- Umsetzung nach Spec; Freigabe von Plan und Regeltext durch den Owner (siehe `STORY-024`).

### Open

- Siehe Kopf.
