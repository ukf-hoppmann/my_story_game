# TASK-121 — Architekturregeln für das Frontend festlegen (Spec)

Neuer Scope `frontend` (`architecture/frontend.md`) für `Frontend-Web/src/**`:

1. Imports MUST point in one direction: `routes` → `app` → `features` → `components` → `api`, `icons`, `utils`, `i18n`. A screen MUST NOT import from another screen. Enforced by a test.
2. A component shows data and passes events on. Behavior over time (polling, a running turn, scroll position, remembered choices) MUST live in a hook. A calculation or rule MUST be a plain function without React and have its own tests.
3. Server data MUST be read and changed only through `api/`. A component MUST NOT keep a second copy of it; an unsaved form draft is not a copy.
4. The backend decides every rule of the game. The frontend MUST NOT decide when something happens that changes a run or causes costs. Only exception: automatic scene images. A further exception needs the owner's approval.
5. A UI part needed in a second place MUST move to `components/` and into `catalog-frontend.md` in the same change.
6. A component SHOULD have one task. There is no line limit.
7. Visible text MUST come from the translation files.

- `features/wizard/stylePresets.ts` zieht nach `components/PromptProfile/` um; damit ist die einzige Abweichung von Regel 1 behoben.
- `Wizard` und `SettingForm` in `ImageSettings.tsx` bleiben, bis dort ohnehin etwas geändert wird. `Play` wird mit `TASK-122` aufgeteilt.
- Ein Test prüft die Importrichtung.
