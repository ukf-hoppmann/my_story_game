# Android-App

Die App mit eigener Oberfläche (Capacitor, `src/`, `android/`): anmelden und
entsperren, Bibliothek, neues Spiel in vier Schritten, Spielen mit
Szenenbildern, Welt, Ziele, Chronik und Stil. Die Admin-Einstellungen gibt es
nur auf der Website.

Maßgeblich ist die Fensterbreite: unter 600 wie auf dem Handy, ab 600 steht die
Leiste eines Spiels links, ab 840 (bei mindestens 480 Höhe) stehen Geschichte
und gewählte Seite nebeneinander.

Die Oberfläche steckt in der APK und spricht direkt mit dem Backend. Code der
Website kommt über den Alias `@web/*` aus `Frontend-Web/src`; die Pakete dafür
bringt `apk/node_modules` mit. Regeln:
[Scope android-app](../docs/development/architecture/android-app.md).

Schlüssel, Weitergabe, Installation und Prüfliste:
[docs/techdocs/operations/android-app.md](../docs/techdocs/operations/android-app.md).

## Voraussetzungen

- Node.js 24 oder neuer
- JDK 21 oder neuer (`JAVA_HOME` oder `java` im Pfad)
- Android-SDK (`ANDROID_HOME` gesetzt oder am Ort von Android Studio) mit
  `platforms;android-37.0` und `build-tools;36.0.0`, z. B. über die
  [Command-line Tools](https://developer.android.com/studio#command-line-tools-only):

```bash
sdkmanager --licenses
sdkmanager "platforms;android-37.0" "build-tools;36.0.0"
```

Läuft ab Android 8. Ab Android 11 mit Gerätesperre verlangt die App beim Start
und nach 15 Minuten im Hintergrund Fingerabdruck, Gesicht oder die Gerätesperre.

## Bauen

Am einfachsten im Repository-Root mit
[`./story-starter apk`](../docs/techdocs/operations/story-starter.md#android-app-bauen-apk);
der Befehl prüft die Voraussetzungen, baut alles, fragt das Passwort des
Signaturschlüssels verdeckt ab und legt die fertige APK in `releases/`.

Von Hand, alle Befehle in `apk/`. Die Adresse des Backends steht nicht im
Repository und wird beim Web-Build mitgegeben (`https`, ohne Schrägstrich am
Ende); ohne sie bricht der Bau ab.

```bash
npm ci
npm run typecheck && npm run lint && npm test
VITE_API_BASE_URL=https://<Backend-Domain> npm run build
npx cap sync android
cd android
./gradlew testDebugUnitTest assembleDebug
```

Die Debug-APK liegt dann in `android/app/build/outputs/apk/debug/`. Ihre Kennung
endet auf `.debug`, sie lässt sich also neben der echten App installieren. Sind
beide installiert, fragt Android nach der Anmeldung, welche sie öffnen soll.

Signierte Ausgabe, nach Web-Build und `cap sync` in `android/`:

```bash
export STORY_GAME_KEYSTORE=/pfad/ausserhalb/des/repositorys/story-game.keystore
export STORY_GAME_KEY_ALIAS=storygame
read -rs STORY_GAME_KEYSTORE_PASSWORD
export STORY_GAME_KEYSTORE_PASSWORD STORY_GAME_KEY_PASSWORD="$STORY_GAME_KEYSTORE_PASSWORD"
./gradlew assembleRelease
"$ANDROID_HOME"/build-tools/36.0.0/apksigner verify --print-certs \
    app/build/outputs/apk/release/story-game-*-release.apk
```

Ohne `STORY_GAME_KEYSTORE` entsteht `…-release-unsigned.apk`, die sich nicht
installieren lässt.

## Neue Ausgabe

Die Oberfläche steckt in der APK: Jede Änderung an ihr, auch an gemeinsamem
Code aus `Frontend-Web/src`, erreicht die Handys nur mit einer neuen Ausgabe.
Der `versionCode` wird nicht von Hand gepflegt, sondern aus der Version
berechnet (`MAJOR × 10000 + MINOR × 100 + PATCH`; `MINOR` und `PATCH` höchstens
99). Vor dem Bau:

1. `apkVersion` in `android/gradle.properties` erhöhen, z. B. von `0.2.0` auf
   `0.2.1` (`versionCode` 200 → 201).
2. Dieselbe Version in der Zeile `apk=` von `docs/VERSION` eintragen.
3. Beide Dateien committen und bauen; der Befehl nennt Version und
   `versionCode`.

APK, Schlüssel, Passwörter und die echte Domain kommen nie ins Repository.
