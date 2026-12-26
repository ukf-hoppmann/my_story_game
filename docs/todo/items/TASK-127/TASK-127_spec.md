# TASK-127 — Spezifikation

Kleine, voneinander unabhängige Funde aus `STORY-025`. Stellen am Code geprüft
auf `main` mit Backend 0.9.3 und Frontend 0.7.7. „Frage“ verweist auf die
offenen Fragen in den Notizen; diese Funde erst nach der Entscheidung umsetzen.

## Bedienung

| Nr. | Fund | Stelle | Ergebnis |
|---|---|---|---|
| 1 | Nach dem Wechsel in „Welt“ und zurück ist ein mehrzeiliges Eingabefeld nur eine Zeile hoch, bis man tippt | `Frontend-Web/src/routes/Play/useActionDraft.ts`: Die Höhe wird nur bei geändertem Text oder Inhalt berechnet, nicht wenn das Feld neu erscheint | Das Feld hat sofort die passende Höhe |
| 2 | „Ziele“ in der Navigation sieht aus wie ein Eintrag, tut aber nichts | `Frontend-Web/src/routes/Play/PlayNav.tsx` | Keine Änderung: bleibt als Platzhalter, bis Ziele umgesetzt werden (Owner) |
| 3 | Bei 420 px Breite macht die Reiterleiste die Einstellungsseite 739 px breit, auf allen Reitern | Klasse `settings` in `Frontend-Web/src/routes/Settings/`: Sie wird nicht schmaler als ihr Inhalt, deshalb greift das Wischen in `components/Tabs/Tabs.css` nicht | Die Seite scrollt bei 360 und 420 px auf keinem Reiter seitlich, die Reiter stehen in einer Zeile, die sich seitlich wischen lässt (Owner) |
| 4 | „Auf Original zurücksetzen“ ist ausgegraut, solange ein Text nie bearbeitet wurde, auch wenn das mitgelieferte Original neuer ist | `Frontend-Web/src/routes/Settings/Settings.tsx` (`disabled={!version.is_modified …}`) ; Ursache: `SeedPromptPackages` erneuert vorhandene Texte nie | Offen (Notizen, Punkt 4): nie bearbeitete Texte beim Start erneuern oder nur den Knopf aktivieren, sobald der Text vom Original abweicht; ebenso bei der Modellwahl (`ModelSettings.tsx`) |

## Verhalten

| Nr. | Fund | Stelle | Ergebnis |
|---|---|---|---|
| 5 | Ein beschädigter Spielstand wird beim Ändern der Einstellungen und der Figur, beim Speichern eines Zugs und beim Neu-Erzählen nicht als `persistence_consistency_failed` gemeldet | Schreibwege `update_configuration`, `commit_turn` und `rewind` in `Backend/src/story_game/infrastructure/persistence/postgres/`; Notizen von `TASK-115` | Dieselbe Fehlerart wie beim Laden (500 `persistence_consistency_failed`) |
| 6 | Bleibt nach einem Zusammenfassungs-Fenster von 20 Zügen ein Rest unter N, folgt er erst, wenn wieder N Züge offen sind; die Spec von `TASK-117` sagt „beim nächsten Zug“ | `plan_summary_window` in `Backend/src/story_game/application/story_summary/policy.py` | Frage 2 |
| 7 | `app.toml` erlaubt beim Abstand der Zusammenfassung mehr als 20, Oberfläche und API nur 1 bis 20 | `Backend/src/story_game/infrastructure/configuration/app_config.py` | Beim Start gilt dieselbe Grenze 1 bis 20, mit klarer Fehlermeldung |

## Code und Doku

| Nr. | Fund | Stelle | Ergebnis |
|---|---|---|---|
| 8 | Frontend-Regel 2: Verhalten steckt in Komponenten | Abfrage in `SceneArt.tsx`, Tasten in `SceneImageLightbox.tsx`, Außenklick in `HeaderMenu.tsx`, Vorbelegung in `Wizard.tsx`, Feldhöhe in `Settings.tsx` | Eigene Hooks mit Tests; Bedienung und Aussehen unverändert |
| 9 | Frontend-Regel 7: fester Text statt Übersetzung | Platzhalter „melancholic“ in `NewOptionForm.tsx` | Text steht in der Übersetzungsdatei |
| 10 | Frontend-Tests liegen neben dem Code, die Testregel des Harness verlangt `Backend/tests` | `Frontend-Web/src/**/*.test.ts(x)` | Frage 3 |
| 11 | Das README nennt Node 20, Vitest 5 verlangt mindestens 22.12 (GitHub prüft mit 22) | `README.md` | README nennt die richtige Version |
| 12 | Beim falschen Anbieter heißt es mal „LM-Studio-Adapter“, mal „LM Studio-Adapter“ | `_adapter_name` in `task_adapter.py` und `scene_image_adapters.py` (`Backend/src/story_game/infrastructure/llm/openai_compatible/`) | Überall „LM-Studio-Adapter“, die zweite Fassung entfällt |
| 13 | Fünf verirrte Dateien sind versioniert | `Backend/src/story_game/{application,domain}/__pycache__/*.d.er` | Frage 4 |

## Nicht Teil des Tasks

- Frontend-Regel 6: `Wizard` und `SettingForm` in `ImageSettings.tsx` werden
  erst geteilt, wenn dort ohnehin etwas geändert wird (Spec von `TASK-121`).
- Die Kopien von `formatDateTime` (Regel 5) gibt es nicht mehr; alle Stellen
  nutzen `utils/formatDateTime.ts`.
