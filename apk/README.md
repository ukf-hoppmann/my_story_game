# Android-App

Hier liegen zwei Apps mit derselben Kennung:

- **Die App mit eigener Oberfläche** (Capacitor, `src/`, `android/`): im Aufbau,
  bisher nur Anmelden, Entsperren und Abmelden.
- **Die bisherige Hülle** (`app/` und die Gradle-Dateien direkt in diesem
  Ordner): bleibt, bis die neue App sie ersetzt.

## App mit eigener Oberfläche

Die Oberfläche steckt in der APK und spricht direkt mit dem Backend. Code der
Website kommt über den Alias `@web/*` aus `Frontend-Web/src`; die Pakete dafür
bringt `apk/node_modules` mit. Regeln:
[Scope android-app](../docs/development/architecture/android-app.md).

Voraussetzungen: Node.js 24, JDK 21, Android-SDK (`ANDROID_HOME` gesetzt) mit
`platforms;android-37.0`. Läuft ab Android 8. Ab Android 11 mit Gerätesperre
verlangt die App beim Start und nach 15 Minuten im Hintergrund Fingerabdruck,
Gesicht oder die Gerätesperre.

Alle Befehle in `apk/`. Die Adresse des Backends steht nicht im Repository und
wird beim Web-Build mitgegeben (`https`, ohne Schrägstrich am Ende); ohne sie
bricht der Bau ab.

```bash
npm ci
npm run typecheck && npm run lint && npm test
VITE_API_BASE_URL=https://<Backend-Domain> npm run build
npx cap sync android
cd android
./gradlew testDebugUnitTest assembleDebug
```

Die Debug-APK liegt in `android/app/build/outputs/apk/debug/`. Ihre Kennung
endet auf `.debug`, sie lässt sich also neben der echten App installieren. Sind
beide installiert, fragt Android nach der Anmeldung, welche sie öffnen soll.
Eine signierte Ausgabe entsteht mit `./gradlew assembleRelease` und denselben
`STORY_GAME_*`-Variablen wie bei der Hülle; die Version kommt aus
`gradle.properties` (`apkVersion`).

## Bisherige Hülle

Die Hülle ist eine „Trusted Web Activity“: Sie öffnet das Online-Frontend im
Browser des Handys, ohne Browserleiste. Sie hat keinen eigenen Programmcode
(nur die `LauncherActivity` aus `androidbrowserhelper`), fordert keine
Berechtigungen für Kamera, Standort oder Benachrichtigungen an und läuft ab
Android 7.

Schlüssel, Weitergabe, Installation und Prüfliste:
[docs/techdocs/operations/android-app.md](../docs/techdocs/operations/android-app.md).

### Bauen

Am einfachsten im Repository-Root mit
[`./story-starter apk`](../docs/techdocs/operations/story-starter.md#android-app-bauen-apk);
der Befehl prüft die Voraussetzungen und fragt das Passwort verdeckt ab. Die
Gradle-Befehle darunter tun dasselbe von Hand.

Voraussetzungen: JDK 17 oder neuer und das Android-SDK (`ANDROID_HOME` gesetzt)
mit `platforms;android-36` und `build-tools;36.0.0`, z. B. über die
[Command-line Tools](https://developer.android.com/studio#command-line-tools-only):

```bash
sdkmanager --licenses
sdkmanager "platforms;android-36" "build-tools;36.0.0"
```

Alle Befehle in `apk/`. Die Domain des Frontends steht nicht im Repository und
wird immer mitgegeben (ohne `https://`); ohne sie bricht der Bau ab.

```bash
./gradlew -PstoryGameHost=<Frontend-Domain> assembleDebug lintDebug
```

Signierte Ausgabe:

```bash
export STORY_GAME_KEYSTORE=/pfad/ausserhalb/des/repositorys/story-game.keystore
export STORY_GAME_KEY_ALIAS=storygame
read -rs STORY_GAME_KEYSTORE_PASSWORD
export STORY_GAME_KEYSTORE_PASSWORD STORY_GAME_KEY_PASSWORD="$STORY_GAME_KEYSTORE_PASSWORD"
./gradlew -PstoryGameHost=<Frontend-Domain> assembleRelease
"$ANDROID_HOME"/build-tools/36.0.0/apksigner verify --print-certs \
    app/build/outputs/apk/release/story-game-*-release.apk
```

Der ausgegebene SHA-256-Fingerabdruck muss dem in
`Frontend-Web/public/.well-known/assetlinks.json` entsprechen. Ohne
`STORY_GAME_KEYSTORE` entsteht `…-release-unsigned.apk`, die sich nicht
installieren lässt.

### Neue Ausgabe

Android installiert ein Update nur mit höherem `versionCode`. Er wird nicht
von Hand gepflegt, sondern aus der Version berechnet
(`MAJOR × 10000 + MINOR × 100 + PATCH`; `MINOR` und `PATCH` höchstens 99).
Vor dem Bau:

1. `apkVersion` in `gradle.properties` erhöhen, z. B. von `0.1.0` auf `0.1.1`
   (`versionCode` 100 → 101).
2. Dieselbe Version in der Zeile `apk=` von `docs/VERSION` eintragen.
3. Beide Dateien committen und bauen; der Befehl nennt Version und
   `versionCode`. Nötig ist eine neue Ausgabe nur,
wenn sich Name, Symbol, Adresse oder die Hülle selbst ändern. Alles andere
kommt mit dem Deployment des Frontends.

APK, Schlüssel, Passwörter und die echte Domain kommen nie ins Repository.
