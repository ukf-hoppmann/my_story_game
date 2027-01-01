# NEW-android-apk — Android-App als APK (Spec)

Gilt für alle Aufgaben der Story. Regeln für Code: `docs/development/architecture.md`
mit dem Scope `android-app`. Reihenfolge und Sitzungen: `apk/PLAN.md`.

## Ergebnis

Capacitor-App (Android) mit React und TypeScript in `apk/`. Die Oberfläche
steckt in der APK und spricht direkt mit dem Backend. Kein Store, kein iPhone,
keine Admin-Einstellungen. Die Website bleibt unverändert.

## Aufbau von `apk/`

| Pfad | Inhalt |
|---|---|
| `apk/src/` | Oberfläche der App: `app/` (Start, Store, Anmeldung, Navigation), `screens/<Ansicht>/`, `ui/` (Bausteine der App), `native/` (Zugriff auf Gerätefunktionen), `i18n/<bereich>.json` |
| `apk/tests/` | Tests (Vitest) |
| `apk/android/` | natives Projekt von Capacitor |
| `apk/design/` | bestätigter Entwurf, nur Vorlage |
| `apk/app/` und Gradle-Dateien direkt in `apk/` | alte Hülle, bleibt bis `NEW-app-integration` unberührt |

- Gemeinsamer Code kommt über den Alias `@web/*` aus `Frontend-Web/src`, nur
  aus den im Scope `android-app` erlaubten Ordnern.
- `react`, `react-dom`, `react-redux`, `@reduxjs/toolkit`, `i18next`,
  `react-i18next` und `react-router-dom` gibt es zur Laufzeit genau einmal: aus
  `apk/node_modules` (`resolve.dedupe` in Vite, passende `paths` in
  TypeScript), in denselben Versionen wie in `Frontend-Web`. Die App baut ohne
  `Frontend-Web/node_modules`.
- App-Kennung bleibt `io.github.ukf_hoppmann.storygame`, der Signaturschlüssel
  bleibt derselbe, damit ein Update möglich ist.

## Oberfläche

- Vorlage ist `apk/design/`. Farben und Schriften kommen aus
  `Frontend-Web/src/styles/tokens.css`; Schriften liegen in der APK, nichts
  wird von Google geladen.
- Texte: vorhandene Schlüssel der Website wiederverwenden, neue nur in
  `apk/src/i18n/`. Deutsch, kurz, Du-Form.
- Bedienflächen mindestens 44 × 44 Pixel; Systemleisten und Notch verdecken
  nichts; Android-Schriftgröße bis 130 % bricht nichts.
- Zurück-Taste: schließt zuerst Listen und Dialoge, geht dann zurück, verlässt
  am Ende die App.
- Auswahlen mit mehreren Werten öffnen eine Liste von unten (`ui/`-Baustein).
- Jede Ansicht hat Zustände für Laden, Fehler mit „Erneut versuchen“ und leer.
  Startet das Backend erst (bis etwa eine Minute), erscheint „Server startet …“
  statt eines Fehlers.

## Öffentliches Repository

Echte Domains, APK-Dateien, Schlüssel, Passwörter und Zugangsdaten stehen nie
in Dateien, Commits, Commit-Texten oder Logs. In Dokumenten stehen
`<Backend-Domain>` und `<Frontend-Domain>`. Die Adresse des Backends kommt beim
Bauen über `VITE_API_BASE_URL`.
