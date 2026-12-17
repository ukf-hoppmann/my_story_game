# NEW-hintergrundzug — Spec: Storyzug im Hintergrund, Eingabe geht nie verloren

Verbindlich: `docs/development/architecture.md`, Scopes `persistence`
(Regeln 1–3) und `story-turn` (Regeln 6–7). Freigabe zur Umsetzung durch den
Projekteigentümer am 2026-12-17; je Task wird der Umsetzungsplan aus dieser
Spec erstellt.

## Ziel

Eine Spielereingabe wird gespeichert, bevor ein LLM läuft. Der Zug läuft im
Hintergrund; das Frontend fragt den Status ab. Fehler und Timeouts sind
sichtbar und überleben Neuladen und Neustart.

## Datenmodell (Migration `010_player_inputs.sql`)

Tabelle `player_inputs`:

| Spalte | Typ | Regel |
|---|---|---|
| `input_id` | UUID PK | in der Anwendung erzeugt |
| `run_id` | UUID | FK `game_runs`, `ON DELETE CASCADE` |
| `issuer`, `subject` | TEXT | wer die Eingabe abgeschickt hat |
| `text` | TEXT | nicht leer, getrimmt |
| `status` | TEXT | `pending`, `done`, `failed`, `archived` |
| `error_kind` | TEXT NULL | gesetzt genau dann, wenn `failed` |
| `error_message` | TEXT NULL | gesetzt genau dann, wenn `failed` |
| `timeout_seconds` | DOUBLE PRECISION NULL | nur bei `error_kind = model_timeout` |
| `turn_id` | UUID NULL | gesetzt genau dann, wenn `done` (Verweis auf `story_turns`) |
| `created_at`, `updated_at` | TIMESTAMPTZ | |
| `archived_at` | TIMESTAMPTZ NULL | gesetzt genau dann, wenn `archived` |

- Partieller Unique-Index: höchstens eine Zeile `pending` je `run_id`.
- Backfill: für jeden bestehenden `story_turns`-Eintrag eine Zeile `done` mit
  `input_id = turn_id`, `text = player_input`, Identität des Run-Owners.
- `story_turns.player_input` bleibt (append-only, Lesepfad unverändert).

## Application

- Port `PlayerInputStore` (narrow): `create_pending`, `mark_failed`,
  `get(run_id, input_id)`, `open_input(run_id)` (die jüngste nicht
  archivierte Eingabe mit Status `pending` oder `failed`),
  `fail_all_pending(reason)` (für den Start). `done` wird ausschließlich in
  `commit_turn` gesetzt (gleiche Transaktion).
- `CompletedTurnPersistenceRequest` bekommt `input_id`; `commit_turn` setzt die
  Eingabe in derselben Transaktion auf `done` und trägt `turn_id` ein.
- Leaf `SubmitStoryTurn`: prüft Mitgliedschaft und `ACTIVE`, archiviert eine
  vorhandene `failed`-Eingabe des Runs, legt die neue Eingabe `pending` an.
  Ablehnung mit typisiertem Fehler `turn_in_progress`, wenn schon eine
  `pending` ist (HTTP 409).
- `PlayStoryTurn` bekommt die `input_id` im Request und nimmt den Text aus der
  gespeicherten Eingabe. Bei `Failure` setzt der Ausführer die Eingabe auf
  `failed` mit Fehlerart und Meldung; eine unerwartete Exception wird geloggt
  und als `internal_error` gespeichert.
- Neue `StoryTurnErrorKind.MODEL_TIMEOUT = "model_timeout"`: entsteht, wenn
  die LLM-Ursache `LLMErrorKind.TIMEOUT` ist. `LLMError` bekommt das optionale
  Feld `timeout_seconds`, das der OpenAI-kompatible Adapter aus seinen
  Settings setzt (Scope `llm-integration` beachten).
- Ausführung im Hintergrund: ein `BackgroundTurnRunner` in der
  Composition (ein `ThreadPoolExecutor` je Prozess; das Backend läuft mit
  einem Uvicorn-Prozess). Transiente Ergebnisse (Fortsetzungsoptionen,
  `summary_failure`, Anzahl vorgeschlagener Änderungen) hält er im Speicher je
  `input_id`; nach einem Neustart fehlen sie, der Zug ist trotzdem `done`.
- Beim Start der API: `fail_all_pending` mit Meldung „Durch Neustart des
  Backends abgebrochen“ (`error_kind = interrupted`).

## HTTP-API

- `POST /api/v1/runs/{run_id}/turns` Body unverändert (`player_input`) →
  **202** `{ "input_id": "<uuid>", "status": "pending" }`. 409
  `turn_in_progress`, wenn bereits eine Eingabe läuft; bisherige
  Vorprüfungen (Run nicht aktiv, kein Mitglied) bleiben synchron.
- `GET /api/v1/runs/{run_id}/inputs/{input_id}` → `PlayerInputModel`:
  `input_id`, `text`, `status`, `error` (`kind`, `message`,
  `timeout_seconds` | null), `created_at` und bei `done` `result`
  (bisheriges `TurnResultModel`, Fortsetzungsoptionen leer, wenn nicht mehr im
  Speicher).
- Run laden (`GameDocument`): neues Feld `open_input` (`PlayerInputModel` ohne
  `result` | null); jeder `StoryTurnModel` bekommt `input_id`.
- Fehlerarten in `error.kind`: die bisherigen `StoryTurnErrorKind`-Werte plus
  `model_timeout`, `interrupted`, `internal_error`.

## Frontend

- Absenden: die Eingabe erscheint sofort im Verlauf als eigener Prompt mit
  „wird erzählt…“; das Eingabefeld wird geleert und bis zum Ende gesperrt.
- Abfrage alle 2 s über RTK-Query (`pollingInterval`), bis `done` oder
  `failed`. Bei `done` Run neu laden und Fortsetzungsoptionen übernehmen.
- Bei `failed` bleibt der Prompt mit Fehlermeldung im Verlauf;
  `model_timeout` zeigt „Zeitlimit von {timeout_seconds} s erreicht“.
  Texte über i18n (de/en).
- Nach Neuladen: `open_input` aus dem Run zeigen; ist es `pending`, die
  Abfrage fortsetzen.
- Der bisherige „Neu laden“-Button am Fehlerbanner entfällt für Zugfehler.

## Doku

`docs/development/interfaces/persistence.md`, `http-api.md` und betroffene
Techdocs beschreiben den neuen Stand (Skill `harness-techdocs`).

## Tasks

1. `NEW-eingabe-speichern`: Migration, Port, Adapter, `commit_turn` setzt
   `done`, Tests.
2. `NEW-zug-hintergrund`: `SubmitStoryTurn`, Anpassung `PlayStoryTurn`,
   Timeout-Fehlerart, Hintergrund-Runner, Endpoints, Start-Aufräumen, Tests.
3. `NEW-frontend-hintergrundzug`: Frontend wie oben, Tests.
