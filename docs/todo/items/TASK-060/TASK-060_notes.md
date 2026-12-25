# TASK-060 — Run auf den Stand vor einem Prompt zurückspulen (Backend)

## State

- Goal/Status: Abgeschlossen, vom Owner am 2026-12-17 bestätigt. (2026-12-25)
- Next step: Keiner. (2026-12-25)
- Open: Keine.
- Decided:
  - Migration `011_archiving.sql`; Zugnummer und Segment-Kette sind nur unter aktiven Zeilen eindeutig (2026-12-17)
  - Port `RunRewinder.rewind(RewindPersistenceRequest)`, Store-Methode `rewind`, Domain-Methode `GameState.rewound_to` (2026-12-17)
  - Das Zurückspulen archiviert auch die Ziel-Eingabe selbst und jede `failed`-Eingabe; archivierte Eingaben behalten `turn_id` (2026-12-17)
  - Leaf `RewindStoryToInput` mit `RewindError` (`rewind_multiplayer`, `turn_in_progress`, `input_not_found`) (2026-12-17)
  - Ein `failed`-Ziel ergibt `rewound=False`: Es wird nichts zurückgespult, die Eingabe wird nur wieder geöffnet oder ersetzt (`TASK-061`) (2026-12-25)
  - Zurückspulen leert die gespeicherten Fortsetzungsvorschläge (`TASK-073`) (2026-12-25)
- References: Spec STORY-017_spec.md; `TASK-061`; `STORY-016`; `TASK-073`

State confirmed after entry 2026-12-25 — Notizen an den Ist-Stand angepasst (74fdf764e7ae)

## 2026-12-17 — Umsetzung

### Discussed

- Die Spec archiviert „deren Eingaben“ (ab der Zugnummer der Ziel-Eingabe), `ReplayStoryInput` setzt dieselbe Eingabe aber „wieder pending“. Optionen: (a) Ziel-Eingabe beim Zurückspulen auslassen, dann bliebe sie `done` mit archiviertem Zug; (b) wörtlich archivieren und `TASK-061` holt sie zurück. Gewählt (b): ein konsistenter Zustand (`archived`) nach dem Zurückspulen; `TASK-061` braucht dafür eine Port-Methode `archived` → `pending` (turn_id leeren).
- Die Tabelle `player_inputs` verlangte `turn_id` genau bei `done`. Archivierte Eingaben sollen ihren Zug behalten (Historie), deshalb ersetzt Migration 011 die Prüfung: `turn_id` nur bei `done`/`archived`, Pflicht bei `done`.
- Ablehnung bei laufender Eingabe: das Leaf prüft zuerst, der Store prüft unter der Sperre erneut (`GameStateTurnInProgressError`), damit ein verlorenes Rennen gleich gemeldet wird.
- `GameState.rewound_to(target)` in der Domain, damit „Kopie der Ziel-Revision, aktuelle Konfiguration“ als Regel testbar ist und nicht im Adapter steckt.

### Decided

- Abgelehnt: Zurückspulen einer `failed`-Eingabe (kein Zug, nichts zu tun) – das Leaf gibt `rewound=False` zurück.
- Szenenbild-Leser (`get`, `list_for_run`, `load_content`, `find_active`) ignorieren archivierte Bilder.

## 2026-12-25 — Notizen an den Ist-Stand angepasst

### Discussed

- Der Kopf wartete noch auf Bestätigung.
- Offen vom 2026-12-17 (überspannende Zusammenfassung) erledigt: Mit der ausgelieferten Einstellung `[story_summary] interval = 1` deckt jeder Abschnitt genau einen Zug ab, es bleibt also keine Lücke. Bei größerem Intervall entsteht der archivierte Abschnitt neu, sobald sein letzter Zug wieder gespielt ist.
- Überholt: „`failed`-Ziel ohne Schreiben“. Seit `TASK-061` wird die fehlgeschlagene Eingabe dabei wieder geöffnet oder ersetzt.
- Abgeglichen mit dem Code von Backend 0.6.10 und Frontend 0.6.4. An diesem Stand: Backend 2084 Tests mit PostgreSQL bestanden, 10 übersprungen (Live-LM-Studio); Frontend 345 Tests bestanden, `tsc -b` ohne Fehler. Kein echtes Modell, kein echtes Modal, kein Browser-Lauf.

### Decided

- Kopf an Archiv und Code angeglichen; frühere Einträge bleiben unverändert.
