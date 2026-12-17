# NEW-neu-erzaehlen — Spec: Ab hier neu erzählen

Verbindlich: `docs/development/architecture.md`, Scopes `persistence`
(Regel 3) und `story-turn` (Regel 8). Setzt `NEW-hintergrundzug` voraus
(Tabelle `player_inputs`, Hintergrund-Runner, Status-Abfrage). Freigabe zur
Umsetzung durch den Projekteigentümer am 2026-12-17.

## Ziel

An jedem Prompt eines Singleplayer-Runs gibt es „Ab hier neu erzählen“. Der
Run wird auf den Stand vor diesem Prompt zurückgespult, alles Spätere wird
archiviert, und der Prompt (unverändert oder geändert) wird neu erzählt.

## Begriffe

- Ziel-Eingabe: die gewählte Eingabe (`done` mit Zug oder offene `failed`).
- Ziel-Revision: `based_on_revision` des Zugs der Ziel-Eingabe. Bei einer
  `failed`-Eingabe ohne Zug wird nicht zurückgespult.
- Singleplayer: der Run hat genau ein Mitglied.

## Datenmodell (Migration `011_archiving.sql`)

- `archived_at TIMESTAMPTZ NULL` auf `story_turns`, `story_summary_segments`,
  `scene_images`.
- Unique `(run_id, sequence)` auf `story_turns` und der Primärschlüssel
  `(run_id, through_sequence)` auf `story_summary_segments` gelten nur noch für
  nicht archivierte Zeilen (partielle Unique-Indizes; für die Segmente einen
  eigenen Schlüssel `segment_id` oder `(run_id, through_sequence, based_on_revision)`
  als PK einführen).
- Leser des Zustands und der Bildliste ignorieren archivierte Zeilen.

## Zurückspulen (Leaf `RewindStoryToInput`, Store-Methode `rewind`)

Eine Transaktion:

1. Run-Kopf sperren, Basisrevision prüfen (wie `commit_turn`).
2. Neue Revision `current + 1` schreiben: Welt-Snapshot und
   `story_state_metadata` als Kopie der Ziel-Revision, Konfiguration bleibt die
   aktuelle.
3. Züge mit `sequence >= ` Zugnummer der Ziel-Eingabe, deren Eingaben,
   Zusammenfassungs-Abschnitte mit `through_sequence >=` dieser Zugnummer und
   Szenenbilder mit `turn_sequence >=` dieser Zugnummer auf archiviert setzen.
4. Kopf aktualisieren.

Ablehnungen (typisiert): Run hat mehr als ein Mitglied
(`rewind_multiplayer`), eine Eingabe ist `pending` (`turn_in_progress`),
Eingabe gehört nicht zum Run oder ist archiviert (`input_not_found`).
Der geladene `GameState` der neuen Revision enthält nur die nicht
archivierten Züge und Abschnitte.

## Neu erzählen (Leaf `ReplayStoryInput`)

- Request: `run_id`, Initiator, `input_id`, optional `player_input`.
- Kein neuer Text oder gleicher Text (nach Trimmen): Ziel-Eingabe wird wieder
  `pending` (Fehlerfelder geleert), keine neue Zeile.
- Geänderter Text: Ziel-Eingabe wird `archived`, eine neue Eingabe `pending`
  wird an ihre Stelle angelegt.
- Ablauf: Zurückspulen (falls die Ziel-Eingabe einen Zug hat), Eingabe
  setzen, dann den Zug über den Hintergrund-Runner starten.
- API: `POST /api/v1/runs/{run_id}/inputs/{input_id}/replay` Body
  `{ "player_input": "<text>" | null }` → **202**
  `{ "input_id": "<uuid>", "status": "pending" }`; Fehler 409
  (`turn_in_progress`, `rewind_multiplayer`), 404 (`input_not_found`).

## Frontend

- Button „Ab hier neu erzählen“ an jedem Prompt (Züge und offene
  `failed`-Eingabe), nur wenn der Run genau ein Mitglied hat und keine Eingabe
  läuft.
- Dialog: Prompt vorausgefüllt und bearbeitbar; Hinweis „N spätere Züge
  werden archiviert“ (N = Anzahl der Züge ab diesem Prompt minus 1).
- Nach Bestätigung: Run neu laden (spätere Züge verschwinden), dann Abfrage
  wie beim Hintergrund-Zug.

## Nicht Teil

Oberfläche zum Ansehen oder Wiederherstellen archivierter Züge.

## Doku

`docs/development/interfaces/persistence.md`, `http-api.md` und Techdocs.

## Tasks

1. `NEW-zurueckspulen`: Migration, `rewind` im Store, Leaf, Tests.
2. `NEW-neu-erzaehlen-backend`: `ReplayStoryInput`, Endpoint, Tests.
3. `NEW-neu-erzaehlen-frontend`: Button, Dialog, Tests.
