# Frontend-Tests

Vitest mit React Testing Library. Alle Befehle laufen in `Frontend-Web/`.

## Befehle

```bash
npm test                                                            # alle Tests
npx vitest run tests/implementation/unit/utils/formatOptionLabel.test.ts   # eine Datei
npx vitest run tests/implementation/unit/utils/formatOptionLabel.test.ts -t "Teil des Testnamens"   # ein Test
npx tsc -b                                                          # Typprüfung
npm run lint                                                        # Lint
```

## Aufbau

- `setupTests.ts`: Vorbereitung, die vor jeder Testdatei läuft.
- `implementation/unit/`: ein einzelner Baustein, also Funktion, Hook,
  Komponente, Guard oder ein Abschnitt bzw. Tab innerhalb einer Seite.
- `implementation/integration/`: eine ganze Seite aus der Routentabelle oder die
  ganze App, gerendert mit ihren echten Bausteinen.

Beide Ordner spiegeln `src`: Der Test zu `src/routes/Play/Play.tsx` liegt unter
`integration/routes/Play/`, der zu `src/api/client.ts` unter `unit/api/`.

Direkt unter `unit/` prüfen `webAppManifest.test.ts` und `assetlinks.test.ts`
Dateien aus `public/`; der zweite liest dafür auch `../apk/app/build.gradle.kts`.
