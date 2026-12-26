# TASK-121 — Architekturregeln für das Frontend festlegen

## State

- Goal/Status: Regelentwurf vorgelegt, wartet auf den Owner. (2026-12-26)
- Next step: Owner gibt den Entwurf frei oder ändert ihn. (2026-12-26)
- Open:
  - Freigabe der sieben Regeln aus dem Eintrag „Regelentwurf“, ohne feste Zeilengrenze (2026-12-26)
  - Automatische Szenenbilder als einzige Ausnahme im Browser lassen (2026-12-26)
  - Die eine Abweichung in der Importrichtung gleich hier beheben (ändert Kriterium 4) (2026-12-26)
- Decided:
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: `docs/development/architecture.md`, `docs/development/interfaces/catalog-frontend.md`; TASK-039, TASK-054 (Ablage der Frontend-Tests)

State confirmed after entry 2026-12-26 — Regelentwurf (282eb6ea027d)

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
