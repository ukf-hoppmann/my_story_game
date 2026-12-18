# TASK-060 — Run auf den Stand vor einem Prompt zurückspulen (Backend)

## State

- Goal/Status: Umgesetzt, verifiziert (Backend inkl. Postgres und Frontend grün) und bestätigt; abgeschlossen. (2026-12-18)
- Next step: Keiner.
- Open:
  - Eine Zusammenfassung, die den Zugpunkt überspannt (z. B. Zug 1–10, Ziel 8), wird ganz archiviert; die Züge davor sind danach ohne Zusammenfassung, bis die Zusammenfassungslogik sie neu bildet (2026-12-17)
- Decided:
  - Migration `011_archiving.sql`; Zugnummer und Segment-Kette sind nur unter aktiven Zeilen eindeutig (2026-12-17)
  - Port `RunRewinder.rewind(RewindPersistenceRequest)`, Store-Methode `rewind`, Domain-Methode `GameState.rewound_to` (2026-12-17)
  - Das Zurückspulen archiviert auch die Ziel-Eingabe selbst und jede `failed`-Eingabe; archivierte Eingaben behalten `turn_id` (2026-12-17)
  - Leaf `RewindStoryToInput` mit `RewindError` (`rewind_multiplayer`, `turn_in_progress`, `input_not_found`); `failed`-Ziel ergibt `rewound=False` ohne Schreiben (2026-12-17)
- References: Spec STORY-017_spec.md; `TASK-061`; `STORY-016`

State confirmed after entry 2026-12-18 — Notizen an den Ist-Stand angepasst (93c7310e4ff6)

## 2026-12-17 — Umsetzung

### Discussed

- Die Spec archiviert „deren Eingaben“ (ab der Zugnummer der Ziel-Eingabe), `ReplayStoryInput` setzt dieselbe Eingabe aber „wieder pending“. Optionen: (a) Ziel-Eingabe beim Zurückspulen auslassen, dann bliebe sie `done` mit archiviertem Zug; (b) wörtlich archivieren und `TASK-061` holt sie zurück. Gewählt (b): ein konsistenter Zustand (`archived`) nach dem Zurückspulen; `TASK-061` braucht dafür eine Port-Methode `archived` → `pending` (turn_id leeren).
- Die Tabelle `player_inputs` verlangte `turn_id` genau bei `done`. Archivierte Eingaben sollen ihren Zug behalten (Historie), deshalb ersetzt Migration 011 die Prüfung: `turn_id` nur bei `done`/`archived`, Pflicht bei `done`.
- Ablehnung bei laufender Eingabe: das Leaf prüft zuerst, der Store prüft unter der Sperre erneut (`GameStateTurnInProgressError`), damit ein verlorenes Rennen gleich gemeldet wird.
- `GameState.rewound_to(target)` in der Domain, damit „Kopie der Ziel-Revision, aktuelle Konfiguration“ als Regel testbar ist und nicht im Adapter steckt.

### Decided

- Abgelehnt: Zurückspulen einer `failed`-Eingabe (kein Zug, nichts zu tun) – das Leaf gibt `rewound=False` zurück.
- Szenenbild-Leser (`get`, `list_for_run`, `load_content`, `find_active`) ignorieren archivierte Bilder.

## 2026-12-18 — Notizen an den Ist-Stand angepasst

### Discussed

- Kopf sagte „wartet auf Bestätigung“; der Task ist bestätigt und abgeschlossen.

### Decided

- Status und nächster Schritt im Kopf korrigiert.
