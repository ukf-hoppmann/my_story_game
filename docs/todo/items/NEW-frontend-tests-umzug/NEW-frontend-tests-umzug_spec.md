# NEW-frontend-tests-umzug — Spezifikation

Stand geprüft an Frontend 0.7.11 (62 Testdateien, 472 Tests). Reiner Umzug: keine Tests ändern, streichen
oder ergänzen, außer Pfaden.

## Ziel

```
Frontend-Web/tests/
  README.md                     Befehle, auf Deutsch
  setupTests.ts
  implementation/
    unit/                       spiegelt Frontend-Web/src
    integration/                Tests ganzer Ansichten (z. B. Play, Settings, Wizard)
```

Ob ein Test `unit` oder `integration` ist, entscheidet sein Inhalt: Prüft er
eine Ansicht mit mehreren echten Bausteinen zusammen, gehört er zu
`integration`.

## Betroffen

| Stelle | Änderung |
|---|---|
| 62 Dateien `Frontend-Web/src/**/*.test.ts(x)`, `src/setupTests.ts` | mit `git mv` verschieben, damit der Verlauf erhalten bleibt |
| alle relativen Verweise in den Tests (Importe und `vi.mock`) | an den neuen Ort anpassen |
| `Frontend-Web/vite.config.ts` | Pfad von `setupFiles`; Suchmuster nicht einschränken, damit ein Test unter `src` nicht still wegfällt |
| `Frontend-Web/tsconfig.app.json` | `include` um `tests` ergänzen |
| `importDirection.test.ts` | Suchmuster zeigt auf `src`; Tests fallen dort weg |
| `docs/development/architecture/frontend.md`, Regel 1 | Verweis auf den Test |
| `docs/development/architecture.md`, Abschnitt 6 | neuer Satz, siehe unten |
| `README.md`, Abschnitt „Tests“ | nur falls sich ein Befehl ändert |

Satz für die Architekturregeln (vom Owner freigegeben):

> Backend tests live in `Backend/tests`, frontend tests in
> `Frontend-Web/tests`, and tests of the tools in `tools/tests`.

`npm test`, der GitHub-Lauf und `tools/tests` bleiben unverändert.

## Prüfung

- Anzahl der Testdateien und Tests vorher und nachher gleich.
- `npm test`, `npx tsc -b` und `npm run lint` grün.
- Ein absichtlich falscher Import lässt `importDirection.test.ts` weiterhin
  fehlschlagen.
