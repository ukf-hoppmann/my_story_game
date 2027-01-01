# Android-App

Die App ist eine „Trusted Web Activity“: Sie öffnet das Online-Frontend im
Browser des Handys, ohne Browserleiste. Sie hat keinen eigenen Programmcode
(nur die `LauncherActivity` aus `androidbrowserhelper`), fordert keine
Berechtigungen für Kamera, Standort oder Benachrichtigungen an und läuft ab
Android 7.

Schlüssel, Weitergabe, Installation und Prüfliste:
[docs/techdocs/operations/android-app.md](../docs/techdocs/operations/android-app.md).

## Bauen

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

## Neue Ausgabe

Vorher die Version erhöhen: `apkVersion` in `gradle.properties` und die Zeile
`apk=` in `docs/VERSION`. Daraus entsteht der `versionCode`; Android
installiert ein Update nur mit höherem Wert. Nötig ist eine neue Ausgabe nur,
wenn sich Name, Symbol, Adresse oder die Hülle selbst ändern. Alles andere
kommt mit dem Deployment des Frontends.

APK, Schlüssel, Passwörter und die echte Domain kommen nie ins Repository.
