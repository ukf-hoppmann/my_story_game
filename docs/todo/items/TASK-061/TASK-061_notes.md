# TASK-061 — Neu erzählen mit gleicher oder geänderter Eingabe (Backend/API)

## State

- Goal/Status: Umgesetzt, verifiziert (Backend inkl. Postgres und Frontend grün) und bestätigt; abgeschlossen. (2026-12-18)
- Next step: Keiner (Frontend: `TASK-062`).
- Open:
  - Keine (2026-12-17)
- Decided:
  - `RewindPersistenceRequest` bekommt `reopen_input` und `replacement`; `rewind` setzt die Eingabe in derselben Transaktion (2026-12-17)
  - `PlayerInputStore` bekommt `reopen_failed` und `replace_failed` (je eine Transaktion) für `failed`-Ziele ohne Zug (2026-12-17)
  - `RewindStoryToInput` bleibt eigenständiger Leaf und wird von `ReplayStoryInput` (Composite Level 1) komponiert (2026-12-17)
  - Endpoint `POST …/inputs/{input_id}/replay`; die Antwort trägt dieselbe `input_id` bei unverändertem, eine neue bei geändertem Text (2026-12-17)
- References: Spec STORY-017_spec.md; `TASK-060`; `TASK-062`

State confirmed after entry 2026-12-18 — Notizen an den Ist-Stand angepasst (3d5ace2e488e)

## 2026-12-17 — Umsetzung

### Discussed

- Atomarität (Vorgabe des Eigentümers): Zwei getrennte Aufrufe (zurückspulen, dann Eingabe setzen) würden bei einem Absturz einen zurückgespulten Run ohne offene Eingabe hinterlassen. Gewählt: Der Store-Aufruf `rewind` trägt den Wunsch (`reopen_input` oder `replacement`) und führt ihn nach dem Archivieren in derselben Transaktion aus.
- Komposition: `RewindStoryToInput` als Leaf behalten und von `ReplayStoryInput` aufrufen lassen (Reihenfolge sichtbar: Mitglied und aktiver Run → Ziel-Eingabe lesen → Richtlinie unveränderter/geänderter Text → Zurückspulen mit Eingabe-Wunsch → pending-Eingabe lesen; der Runner startet danach im Router). Alternative, `ReplayStoryInput` als Leaf mit allen Regeln, hätte die Regeln doppelt gehalten oder `RewindStoryToInput` ungenutzt gelassen. Kosten: Run und Ziel-Eingabe werden in beiden Operationen gelesen.
- `failed`-Ziel hat keinen Zug: `reopen_failed` (failed → pending) bzw. `replace_failed` (archivieren + neue pending) als Transaktion im `PlayerInputStore`.
- Fehlercodes: `RewindError` wird auf 409 `rewind_multiplayer`, 409 `turn_in_progress`, 404 `input_not_found` abgebildet; `run_not_active` und `revision_conflict` über die bestehenden Wege.
- Leerer oder fehlender Text sowie Text gleich dem gespeicherten (nach Trimmen) gelten als unverändert.

### Decided

- Ein Fehler nach dem Zurückspulen (Test mit Trigger auf `player_inputs`) lässt Revision, archivierte Zeilen und Eingabe unverändert; für `reopen` und `replace` getestet.
- Der Hintergrund-Zug wird im Router erst nach erfolgreichem `apply` gestartet, also nach dem Commit.

## 2026-12-18 — Notizen an den Ist-Stand angepasst

### Discussed

- Kopf sagte „wartet auf Bestätigung“; der Task ist bestätigt und abgeschlossen.

### Decided

- Status und nächster Schritt im Kopf korrigiert.
