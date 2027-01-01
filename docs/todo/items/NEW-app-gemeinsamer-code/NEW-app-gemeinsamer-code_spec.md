# NEW-app-gemeinsamer-code — Spielablauf der Website für die App nutzbar machen (Spec)

Reiner Umbau im `Frontend-Web`: Verhalten und Aussehen der Website bleiben
gleich. Grund: Die App darf nur `api`, `features`, `components`, `icons`, `utils`,
`i18n` und `styles` verwenden, der Spielablauf liegt heute in `routes`.

## Einstellbarer API-Zugriff

In `api/client.ts`:

```ts
export interface ApiConnection {
  baseUrl: string;
  /** Sitzung der App; null = Browser mit Cookie. */
  sessionToken: (() => string | null) | null;
}
export function configureApi(connection: Partial<ApiConnection>): void;
```

- Ohne Aufruf bleibt alles wie heute: `VITE_API_BASE_URL`, `credentials: "include"`.
- Mit `sessionToken`: `credentials: "omit"` und, wenn ein Token da ist,
  `Authorization: Bearer …`. Gilt auch für `fetchSceneImageBlob`.
- Neu: `redeemAppLogin(code, verifier): Promise<{ session_token: string }>` für
  `POST /api/v1/auth/app/session` (Vertrag: `NEW-app-anmeldung-backend`).
- Alle Stellen mit `API_BASE_URL` nutzen die eingestellte Adresse.

## Umzug nach `features/`

| Nach | Aus `routes/` |
|---|---|
| `features/play/` | `Play/`: `actionRules`, `passages`, `sceneImages`, `useActionDraft`, `useAutoSceneImage`, `useImageObjectUrl`, `useReadingWindow`, `useReplay`, `useRunningTurn`, `useSceneImagePolling`, `useZoomPan`, `zoomPan` |
| `features/goals/` | `Play/Goals/`: `goalModel`, `useGoalActions`; `Play/newQuest/`: `questModel`, `useNewMainQuest` |
| `features/world/` | `Play/World/`: `worldModel`, `characterNames` |
| `features/wizard/` | `Wizard/`: `genreImages`, `useCatalogDefaults` |

Fest in Komponenten steckende Abläufe werden eigene Hooks, die Komponente nutzt
sie:

- `features/play/usePlaySession`: das Zusammenspiel aus `Play.tsx` (Spiel laden,
  Entwurf der Eingabe, laufender Zug, Neu erzählen, Absenden, Vorschläge,
  beendete Quest, offene Eingabe im Verlauf). `Play.tsx` behält Ansichten,
  Reiter und Aufteilung.
- `features/wizard/useWizardFlow`: Vorschlag holen, bestätigen und starten samt
  Prüfungen aus `Wizard.tsx`; das Ergebnis meldet die neue Spiel-ID, navigiert
  wird im Bildschirm.
- `features/storySettings/useStorySettings`: Entwurf, Vergleich, Übernehmen und
  Verwerfen aus `StorySettings.tsx` samt der Reihenfolge der Felder.
- Bearbeiten einer Figur: Entwurf und Speichern aus `CharacterProfileSection.tsx`
  nach `features/world/`, sofern dort mehr als Anzeige steckt.

## Regeln

- `features` importiert nichts aus `app` oder `routes`. Hooks mit Store-Zugriff
  nutzen typisierte Hooks, die nur den Teilzustand `wizard` voraussetzen
  (in `features/wizard/`), nicht `app/hooks`.
- `features/` enthält keine Anzeige und kein CSS. Bildschirme bleiben in `routes`.
- Hooks, die Browser-Funktionen brauchen, die es in der App genauso gibt
  (`localStorage`, `visibilitychange`), bleiben, wie sie sind.

## Tests

Bestehende Tests vorher und nachher grün, geändert nur an Importpfaden; Tests
ziehen mit ihrem Teil um. Neue Tests nur für `configureApi`, `redeemAppLogin` und
die neuen Hooks, soweit bestehende Bildschirmtests sie nicht abdecken. Prüfen:
Typen, Lint, alle Tests, Produktions-Build. `catalog-frontend.md` nachziehen.

## Nicht Teil

Backend, `apk/`, sichtbare Änderungen, Verbesserungen nebenbei.
