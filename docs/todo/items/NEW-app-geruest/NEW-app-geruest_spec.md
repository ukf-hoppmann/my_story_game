# NEW-app-geruest — App-Gerüst mit Anmeldung (Spec)

Aufbau, Alias und Regeln: Spec von `NEW-android-apk`.

## Umfang

- Capacitor-Projekt in `apk/` (`package.json`, `capacitor.config.ts`, Vite,
  TypeScript, Vitest, Oxlint) und `apk/android/`. Aktuelle stabile
  Capacitor-Version; die mitgebrachten Mindest- und Zielversionen für Android
  gelten. Herkunft der App ist `https://localhost`.
- App-Name „Story Game“, Symbol und Startbild aus der alten Hülle.
- `android:allowBackup="false"`; kein Klartext-HTTP im Release-Bau.
- Debug-Bau bekommt die Kennung mit dem Zusatz `.debug`, damit er neben der
  echten App installierbar ist, und denselben Rücksprung.
- Version aus `apk/gradle.properties` (`apkVersion`), `versionCode` nach der
  bisherigen Formel. Signatur über dieselben Umgebungsvariablen wie die Hülle.
- Bau: `npm ci`, `npm run build`, `npx cap sync android`, `./gradlew` in
  `apk/android`. Ohne `VITE_API_BASE_URL` bricht der Bau mit klarer Meldung ab.
- CI: neuer Job „App“ mit `npm ci`, Typen, Lint, Tests, Web-Build (ohne APK).
- Test für die Importregeln des Scopes `android-app`, nach dem Muster von
  `importDirection.test.ts`.

## Anmeldung in der App

- `verifier`: 32 Zufallsbytes, BASE64URL; `app_challenge` mit Web Crypto.
- Anmeldeseite mit `@capacitor/browser` (Custom Tab), nie in der WebView.
- Rücksprung `io.github.ukf-hoppmann.storygame://login` über einen Intent-Filter
  und `@capacitor/app`; auch wenn Android die App währenddessen beendet hat
  (`getLaunchUrl`). Der `verifier` überlebt deshalb in `localStorage`, höchstens
  10 Minuten, und wird nach dem Tausch gelöscht.
- Nach dem Tausch: Browserfenster schließen, Token speichern, `configureApi`
  nutzt ihn. Abbruch des Fensters führt zurück zur Startseite, `error=1` zu einer
  Meldung mit „Erneut versuchen“. Ein Rücksprung ohne laufende Anmeldung wird
  ignoriert.
- 401 im Betrieb: Token löschen, Startseite mit „Bitte melde dich neu an“.
  Kein Netz oder 5xx löscht den Token nicht.
- Abmelden: `POST /api/v1/auth/logout`, danach Token, RTK-Cache und Entwürfe
  löschen; der Token wird auch gelöscht, wenn das Backend nicht antwortet.

## Ablage der Sitzung

Schnittstelle in `apk/src/native/sessionVault.ts`, umgesetzt als eigenes kleines
Kotlin- oder Java-Plugin in `apk/android`:

```ts
interface SessionVault {
  save(token: string): Promise<void>;
  /** null: nichts gespeichert oder nicht mehr lesbar. */
  load(): Promise<string | null>;
  clear(): Promise<void>;
}
```

Der Token liegt mit einem Schlüssel aus dem Android Keystore verschlüsselt im
privaten Speicher, nie im `localStorage` und nie im Log. Das Plugin ist so
gebaut, dass `NEW-app-fingerabdruck` nur den Schlüssel und `load` ändert.

## Ansichten

Startseite mit „Anmelden“, angemeldet eine einfache Seite mit Name und
„Abmelden“ (wird von `NEW-app-spielen` ersetzt), „Server startet …“, kein Netz.

## Tests

Oberfläche und Ablauf mit Test-Doubles für die Plugins, Importregeln, Regeln des
`verifier`. Gebaut werden Debug-APK und alte Hülle. Läuft kein Emulator, steht
das ausdrücklich im Bericht; die Prüfung am Gerät folgt in `NEW-app-fingerabdruck`.
