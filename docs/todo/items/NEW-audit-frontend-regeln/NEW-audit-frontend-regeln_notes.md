# NEW-audit-frontend-regeln — Architekturregeln für das Frontend festlegen

## State

- Goal/Status: Befund dokumentiert, nicht begonnen. (2026-12-26)
- Next step: Regelentwurf mit dem Owner besprechen. (2026-12-26)
- Open:
  - Wie streng: wenige Grundregeln oder feste Grenzen, etwa für die Größe einer Komponente (2026-12-26)
- Decided:
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: `docs/development/architecture.md`, `docs/development/interfaces/catalog-frontend.md`; TASK-039, TASK-054 (Ablage der Frontend-Tests)

State confirmed after entry 2026-12-26 — Befund aus dem Audit (2d5f2e5160d6)

## 2026-12-26 — Befund aus dem Audit

### Discussed

- Alle Scopes in `architecture.md` zeigen auf `Backend/…`. Für das Frontend gibt es nur den Katalog der Bausteine, keine Regeln; der Hook verlangt dort keinen Scope.
- Folgen, die im Audit sichtbar wurden: `Play.tsx` ist fast eine einzige Komponente (`NEW-audit-play-aufteilen`), und die Verlaufsliste wurde dreimal gebaut (`NEW-audit-verlaufsliste`).
- Regel 4 („eine Policy entscheidet, wann etwas passiert“) ist für das Frontend ungeklärt: `isSceneImageDue` in `routes/Play/sceneImages.ts` entscheidet im Browser über automatische Szenenbilder. Das ist bewusst so gewählt (`TASK-039`), hat aber zur Folge, dass ein Bild nur entsteht, solange die Play-Seite offen ist.

### Decided

- Task aus dem Audit anlegen (Owner, 2026-12-26).

### Open

- Siehe Kopf.
