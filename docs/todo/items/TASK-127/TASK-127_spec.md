# TASK-127 — Spezifikation

Kleine, voneinander unabhängige Funde aus `STORY-025`. Stellen am Code geprüft
auf `main` mit Backend 0.9.3 und Frontend 0.7.7. Alle Punkte sind mit dem Owner
einzeln besprochen und entschieden (2026-12-26). Umzusetzen sind Nr. 1, 3, 4, 5,
7, 8, 9, 11, 12 und 13; Nr. 2 und 6 bleiben, Nr. 10 ist ein eigener Task.

## Bedienung

| Nr. | Fund | Stelle | Ergebnis |
|---|---|---|---|
| 1 | Nach dem Wechsel in „Welt“ und zurück ist ein mehrzeiliges Eingabefeld nur eine Zeile hoch, bis man tippt | `Frontend-Web/src/routes/Play/useActionDraft.ts`: Die Höhe wird nur bei geändertem Text oder Inhalt berechnet, nicht wenn das Feld neu erscheint | Das Feld hat sofort die passende Höhe |
| 2 | „Ziele“ in der Navigation sieht aus wie ein Eintrag, tut aber nichts | `Frontend-Web/src/routes/Play/PlayNav.tsx` | Keine Änderung: bleibt als Platzhalter, bis Ziele umgesetzt werden (Owner) |
| 3 | Bei 420 px Breite macht die Reiterleiste die Einstellungsseite 739 px breit, auf allen Reitern | Klasse `settings` in `Frontend-Web/src/routes/Settings/`: Sie wird nicht schmaler als ihr Inhalt, deshalb greift das Wischen in `components/Tabs/Tabs.css` nicht | Die Seite scrollt bei 360 und 420 px auf keinem Reiter seitlich, die Reiter stehen in einer Zeile, die sich seitlich wischen lässt (Owner) |
| 4 | Verbesserte Anweisungen aus einem Update wirken in einer bestehenden Datenbank nicht, und „Auf Original zurücksetzen“ ist dafür ausgegraut | `SeedPromptPackages` (`application/prompt_management/operations.py`) und `SeedModelSettings` (`application/model_settings/operations.py`) ergänzen nur Fehlendes | Nie bearbeitete Einträge werden beim Start erneuert, siehe unten (Owner) |

**Zu Nr. 4, Erneuern beim Start:**

- Nie bearbeitet heißt: Die aktive Fassung stammt aus der Datei (`toml_seed`
  oder `toml_reset`), nicht aus der Oberfläche (`ui`). Weicht sie vom
  mitgelieferten Original ab, wird das Original als neue Fassung angehängt.
  Der alte Text bleibt im Verlauf.
- In der Oberfläche bearbeitete Einträge, selbst angelegte Optionen und der
  Papierkorb bleiben unberührt.
- Es gilt für das `default` und alle Prompt-Sätze sowie für Modell und
  Temperatur je Aufgabe aus der Modellkonfiguration.
- Ein zweiter Start ohne geänderte Dateien schreibt nichts.
- Der Knopf braucht keine Änderung: Grau heißt dann, der Eintrag entspricht dem
  Original.
- `docs/techdocs/configuration.md` beschreibt das Verhalten heute anders
  („danach nicht überschrieben“) und wird angepasst.

## Verhalten

| Nr. | Fund | Stelle | Ergebnis |
|---|---|---|---|
| 5 | Ein beschädigter Spielstand sieht beim Ändern der Story-Einstellungen und beim Speichern eines Zugs wie eine ungültige Eingabe aus (422) oder wird nicht abgefangen | `update_configuration` und `commit_turn` in `Backend/src/story_game/infrastructure/persistence/postgres/store.py` lesen den Stand direkt statt über `_read_stored_state` | Dieselbe Fehlerart wie beim Laden (500 `persistence_consistency_failed`) |
| 6 | Bleibt nach einem Zusammenfassungs-Fenster von 20 Zügen ein Rest unter N, folgt er erst, wenn wieder N Züge offen sind; die Spec von `TASK-117` sagt „beim nächsten Zug“ | `plan_summary_window` in `Backend/src/story_game/application/story_summary/policy.py` | Keine Änderung: Der Rest folgt zum nächsten regulären Termin, nichts geht verloren (Owner) |
| 7 | `app.toml` erlaubt beim Abstand der Zusammenfassung mehr als 20, Oberfläche und API nur 1 bis 20 | `Backend/src/story_game/infrastructure/configuration/app_config.py` | Werte außerhalb von 1 bis 20 lehnt der Start ab und nennt Datei, Einstellung und erlaubte Werte. Die Vorgabe steigt von 1 auf 5 (`Backend/configs/app.toml` und Standardwert in `StorySummarySettings`, dazu Doku). Ein in den Einstellungen gespeicherter Wert geht weiter vor (Owner) |

**Zu Nr. 7, keine Lücke im Gedächtnis (Owner):**

- Mit der Vorgabe 5 fehlen dem Modell sonst zeitweise bis zu zwei Züge, die
  nicht mehr im Wortlaut mitgehen und noch nicht zusammengefasst sind.
- Beim Erzählen gehen alle Züge nach dem letzten Absatz im Wortlaut mit,
  mindestens die letzten zwei und höchstens die letzten 20
  (`SelectAlwaysIncluded` in `application/select_always_included.py`, Grenzen
  in `SelectionBudget`).
- Zahl der Absätze (`context_segment_count`) unverändert.
- Der Hinweistext in den Einstellungen („Ab 4 fehlen dem Modell zeitweise …“)
  und die Doku werden angepasst.

## Code und Doku

| Nr. | Fund | Stelle | Ergebnis |
|---|---|---|---|
| 8 | Frontend-Regel 2: Verhalten steckt in Komponenten | Abfrage in `SceneArt.tsx`, Tasten in `SceneImageLightbox.tsx`, Außenklick in `HeaderMenu.tsx`, Vorbelegung in `Wizard.tsx`, Feldhöhe in `Settings.tsx` | Alle fünf in eigene Hooks mit Tests; Bedienung und Aussehen unverändert. Das mitwachsende Textfeld wird ein gemeinsamer Hook für `Settings.tsx` und das Eingabefeld aus Nr. 1; er liegt unter `components/`, weil Ansichten nicht voneinander importieren dürfen (Regel 1), und kommt in `catalog-frontend.md` (Owner) |
| 9 | Frontend-Regel 7: fester Text statt Übersetzung | Platzhalter „melancholic“ in `NewOptionForm.tsx` | „z. B. melancholisch“ aus der Übersetzungsdatei (Owner) |
| 10 | Frontend-Tests liegen neben dem Code und die Tests der Werkzeuge in `tools/tests`, die Testregel des Harness verlangt `Backend/tests` (aus `TASK-054`) | `Frontend-Web/src/**/*.test.ts(x)`, `tools/tests/` | Nicht hier: eigener Task `NEW-frontend-tests-umzug` (Owner) |
| 11 | Das Projekt nennt drei Node-Versionen: README und Ersatzwert in `compose.yaml` 20, GitHub 22, `configs/docker/docker.env` 24; Vitest 5 verlangt mindestens 22.12 | `README.md`, `compose.yaml` (`FRONTEND_NODE_TAG`), `docs/techdocs/configuration.md`, `.github/workflows/pruefung.yml` | Überall 24 (`24-alpine` in Docker); auf GitHub ist der Lauf mit 24 grün (Owner) |
| 12 | Beim falschen Anbieter heißt es mal „LM-Studio-Adapter“, mal „LM Studio-Adapter“ | `_adapter_name` in `task_adapter.py` und `scene_image_adapters.py` (`Backend/src/story_game/infrastructure/llm/openai_compatible/`) | Überall „LM-Studio-Adapter“, die zweite Fassung entfällt |
| 13 | Fünf verirrte Dateien sind versioniert | `Backend/src/story_game/{application,domain}/__pycache__/*.d.er` | Alle fünf löschen (Owner). Es sind Zwischendateien des Prüfprogramms pylyzer; `.gitignore` schließt den Ordner schon aus |

## Prüfung gegen die Architektur

Gelesen am 2026-12-26: `architecture.md` und die Scopes `frontend`,
`llm-integration`, `persistence`, `prompt-profile`, `story-turn`. Kein Punkt
verlangt eine Regeländerung. Zu beachten:

- Nr. 4 bleibt je Bereich eine Operation (`SeedPromptPackages`,
  `SeedModelSettings`); die Verdrahtung entscheidet nichts.
- Nr. 7: Die Kontextauswahl bleibt ohne Modellaufruf und begrenzt nach Anzahl
  (`story-turn`, Regel 2).

## Nicht Teil des Tasks

- Frontend-Regel 6: `Wizard` und `SettingForm` in `ImageSettings.tsx` werden
  erst geteilt, wenn dort ohnehin etwas geändert wird (Spec von `TASK-121`).
- Die Kopien von `formatDateTime` (Regel 5) gibt es nicht mehr; alle Stellen
  nutzen `utils/formatDateTime.ts`.
