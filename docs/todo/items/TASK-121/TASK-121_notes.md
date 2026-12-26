# TASK-121 — Architekturregeln für das Frontend festlegen

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt. In `main` seit Frontend 0.7.7. (2026-12-26)
- Next step: Keiner. (2026-12-26)
- Open: Nichts für diesen Task; gesammelt in STORY-025: Abweichungen von den Frontend-Regeln und der Ort der Frontend-Tests. (2026-12-26)
- Decided:
  - Abschluss bestätigt (Owner, 2026-12-26)
  - Sieben Regeln ohne Zeilengrenze; Szenenbilder bleiben die einzige Ausnahme (Owner, 2026-12-26)
  - `stylePresets.ts` wird in diesem Task verschoben (Owner, 2026-12-26)
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: Spec TASK-121_spec.md; `docs/development/architecture/frontend.md`, `Frontend-Web/src/importDirection.test.ts`; TASK-122, TASK-123, TASK-039, TASK-054

State confirmed after entry 2026-12-26 — Abschluss (1a2c730e936a)

## 2026-12-26 — Befund aus dem Audit

### Discussed

- Alle Scopes in `architecture.md` zeigen auf `Backend/…`. Für das Frontend gibt es nur den Katalog der Bausteine, keine Regeln; der Hook verlangt dort keinen Scope.
- Folgen, die im Audit sichtbar wurden: `Play.tsx` ist fast eine einzige Komponente (`TASK-122`), und die Verlaufsliste wurde dreimal gebaut (`TASK-123`).
- Regel 4 („eine Policy entscheidet, wann etwas passiert“) ist für das Frontend ungeklärt: `isSceneImageDue` in `routes/Play/sceneImages.ts` entscheidet im Browser über automatische Szenenbilder. Das ist bewusst so gewählt (`TASK-039`), hat aber zur Folge, dass ein Bild nur entsteht, solange die Play-Seite offen ist.

### Decided

- Task aus dem Audit anlegen (Owner, 2026-12-26).

### Open

- Siehe Kopf.

## 2026-12-26 — Regelentwurf

### Discussed

**Entwurf** für `architecture/frontend.md`, Scope `frontend`, Pfad `Frontend-Web/src/**`:

1. Imports MUST point in one direction: `routes` → `app` → `features` → `components` → `api`, `icons`, `utils`, `i18n`. A screen MUST NOT import from another screen. Enforced by a test.
2. A component shows data and passes events on. Behavior over time (polling, a running turn, scroll position, remembered choices) MUST live in a hook. A calculation or rule MUST be a plain function without React and have its own tests.
3. Server data MUST be read and changed only through `api/`. A component MUST NOT keep a second copy of it; an unsaved form draft is not a copy.
4. The backend decides every rule of the game. The frontend MUST NOT decide when something happens that changes a run or causes costs. Only exception: automatic scene images. A further exception needs the owner's approval.
5. A UI part needed in a second place MUST move to `components/` and into `catalog-frontend.md` in the same change.
6. A component SHOULD have one task. There is no line limit.
7. Visible text MUST come from the translation files.

**Geprüft am heutigen Code:**

| Regel | Stand |
|---|---|
| 1 | eine Abweichung: `components/PromptProfile/PresetGrid.tsx` importiert `features/wizard/stylePresets.ts`; keine Ansicht importiert eine andere |
| 3 | keine Abweichung gefunden (Textsuche) |
| 5 | Verlaufsliste, kommt mit `TASK-123` |
| 6 | `Play` 582 Zeilen (`TASK-122`), `Wizard` 483, `SettingForm` in `ImageSettings.tsx` 322 |
| 7 | nur der Platzhalter „melancholic“ in `NewOptionForm.tsx` |

- **Zeilengrenze:** Sie wäre leicht prüfbar, träfe aber sofort auch `Wizard` und `SettingForm` und führt zu Aufteilungen nach Länge statt nach Aufgabe. Empfehlung: keine. `Wizard` und `SettingForm` bleiben, bis dort ohnehin etwas geändert wird.
- **Automatische Szenenbilder:** Empfehlung: im Browser lassen, wie in `TASK-039` entschieden. Ist die Seite beim Zugende geschlossen, entsteht das Bild erst nach dem nächsten fertigen Zug, weil die Regel seit dem letzten Bild zählt. Im Backend entstünde es immer, der Zug-Ablauf wäre aber an die Bilderzeugung gekoppelt.
- **Abweichung in Regel 1:** `stylePresets.ts` nach `components/PromptProfile/` verschieben. Kleine Änderung, deshalb Vorschlag: gleich hier statt mit eigenem Task.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.

## 2026-12-26 — Freigegeben

### Discussed

- Die sieben Regeln, die Ausnahme für automatische Szenenbilder und das Verschieben von `stylePresets.ts` vorgelegt.

### Decided

- Bestätigt (Owner, 2026-12-26). Kriterium 4 im Backlog ist angepasst.

### Open

- Nichts.

## 2026-12-26 — Umsetzung und bestehende Abweichungen

### Discussed

- Scope `frontend` angelegt, `stylePresets.ts` samt Test nach `components/PromptProfile/` verschoben, Test für Regel 1 geschrieben. Er war vorher nur wegen `PresetGrid.tsx` → `stylePresets.ts` rot; kein weiterer Befund.
- Gegenprobe: je ein absichtlicher Verstoß (Ansicht importiert Ansicht, `components` importiert `features`) wurde gemeldet, danach zurückgenommen.
- Behandlung der Dateien außerhalb der Ordner (im Test begründet): `main.tsx`, `App.tsx` dürfen alles importieren; `appVersion.ts` darf von überall gelesen werden und importiert nichts; `routes/routes.tsx` darf als einzige mehrere Ansichten importieren; `styles/` ist unterste Ebene; Tests und `setupTests.ts` sind ausgenommen. Ein neuer Ordner oder eine neue Datei ohne Zuordnung lässt den Test scheitern.

**Bestehende Abweichungen** (Stand nach der Änderung; Regel 2 aus einer Textsuche, nicht vollständig geprüft):

| Regel | Abweichung | Task |
|---|---|---|
| 1 | keine mehr | — |
| 2 | Verhalten in Komponenten: `Play.tsx` (Abfrage des Zugs, Scrollposition, gemerkte Einstellungen) | `TASK-122` |
| 2 | Verhalten in Komponenten: Abfrage in `SceneImageStatus` (`SceneArt.tsx`), Tasten in `SceneImageLightbox.tsx`, Außenklick in `HeaderMenu.tsx`, Vorbelegung in `Wizard.tsx`, Feldhöhe in `Settings.tsx` | keiner |
| 2 | Rechenfunktionen ohne eigene Tests in `.tsx`-Dateien, u. a. `ImageSettings.tsx`, `Settings.tsx`, `StorySettings.tsx`, `ModelSettings.tsx` | keiner |
| 3, 4 | keine gefunden | — |
| 5 | Verlaufsliste dreimal gebaut | `TASK-123` |
| 5 | `formatDateTime` in `Settings.tsx`, `GameSettings.tsx`, `ModelSettings.tsx` kopiert, obwohl `utils/formatDateTime.ts` existiert (Funktion, kein UI-Teil) | keiner |
| 6 | `Play` | `TASK-122` |
| 6 | `Wizard`, `SettingForm` in `ImageSettings.tsx` | keiner (laut Spec) |
| 7 | Platzhalter „melancholic“ in `NewOptionForm.tsx` | keiner |

- Tests: Vitest 366 bestanden, `tsc -b` ohne Fehler, oxlint nur die zwei vorhandenen Warnungen, `Backend/tests/architecture` 329 bestanden.

### Decided

- Nichts Neues.

### Open

- Siehe Kopf.

## 2026-12-26 — Abschluss

### Discussed

- Der Owner hat den Abschluss zusammen mit der Story bestätigt.

### Decided

- `TASK-121` ist abgeschlossen (Owner).

### Open

- Nichts für diesen Task. In den Notizen von `STORY-025` gesammelt: Abweichungen von den Frontend-Regeln und der Ort der Frontend-Tests.
