# TASK-099 — Weltausschnitt der Extraktion nach der Erzählung, mit Register

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt, in `main` (Backend 0.6.4). (2026-12-26)
- Next step: Doppelte Einträge im zweiten Testspiel ansehen (`TASK-104`). (2026-12-26)
- Open:
  - Wirkung auf doppelte Einträge ist nicht gemessen (LM Studio nur beim Owner). (2026-12-25)
  - Vergleichs-Tool: V3 kann zu Einträgen ohne Einzelheiten nichts mehr nachschlagen; ob V3 so bleibt. (2026-12-25)
- Decided:
  - Die Höchstzahl der Einträge mit Einzelheiten (15) gilt auch für Spielerfigur und Schauplatz; sie stehen im Rang vorn. (2026-12-25)
  - `--app-config` des Vergleichs-Tools entfällt; es diente nur der bisherigen Kontextauswahl. (2026-12-25)
- References: Spec TASK-099_spec.md; STORY-024, TASK-098, TASK-100

State confirmed after entry 2026-12-25 — Umsetzung

State confirmed after entry 2026-12-26 — Abgeschlossen (fea37045621f)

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

## 2026-12-25 — Prüfung am ausgewerteten Spiel

### Discussed

- Code gegen Spec und `story-turn` Regel 3 gelesen. Zusammen mit `TASK-098`: Backend 1645 bestanden, 115 übersprungen; Tools 183 bestanden.
- Neuen Ausschnitt für alle Züge des ausgewerteten Spiels gebildet, ohne Modell: Alle aktiven Einträge stehen immer im Register, die Lampe in jedem Zug mit Einzelheiten. Vorher fehlte sie in fast allen.
- Länge in Zug 10 mit 16 Einträgen: Register 379 Zeichen; Text je Aufruf 2532 (Entitäten), 1069 (Beziehungen), 1898 (Fakten). Nichts gekürzt.
- Ob das Modell das Register nutzt, zeigt erst das Testspiel.

### Open

- Siehe Kopf.

## 2026-12-26 — Abgeschlossen

### Discussed

- Der Owner bestätigt alle wartenden Einträge vor dem zweiten Testspiel. Was nur ein echtes Modell zeigt, wird in `TASK-104` bewertet.

### Decided

- Abgeschlossen (Owner, 2026-12-26).

### Open

- Siehe Kopf.
