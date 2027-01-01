# Plan: Android-App (APK) für Story Game

Stand: 2027-01-01. Vom Owner zur Umsetzung freigegeben; gebaut ist noch nichts.

## Ziel

Bekannte installieren das Spiel auf Android als APK-Datei, ohne Store. Die App
zeigt das Online-Spiel im Vollbild, mit eigenem Symbol und Namen. Auf dem
iPhone bleibt es bei der installierbaren Web-App, denn dort gibt es keine APKs.

## Ansatz: dünne Hülle um die Web-App

Die App ist eine „Trusted Web Activity“ (TWA): Sie öffnet das Online-Frontend
im Browser des Handys, aber ohne Browserleiste. Eine Datei auf der Website
(`assetlinks.json`) belegt, dass App und Website zusammengehören.

| Ansatz | Dafür | Dagegen |
|---|---|---|
| **TWA (Empfehlung)** | Kein zweites Frontend; neue Stände sofort nach dem Deployment; Anmeldung und Cookies bleiben wie im Browser, das Backend bleibt unverändert | Braucht Internet und einen passenden Browser (z. B. Chrome); sonst erscheint eine Browserleiste |
| Capacitor (Frontend in der APK) | Zugriff auf Gerätefunktionen | Frontend läuft unter anderer Adresse: Cookie (`SameSite=Lax`), CORS und Rückkehr nach der Anmeldung müssten im Backend umgebaut werden; jede Änderung braucht eine neue APK |
| Eigene Kotlin-App | Volle Freiheit | Zweites Frontend, dauerhaft doppelte Arbeit |

Eine neue APK ist nur nötig, wenn sich Name, Symbol, Adresse oder die Hülle
selbst ändern.

## Voraussetzungen

- Das Spiel ist unter `<Frontend-Domain>` mit HTTPS erreichbar (`EPIC-005`).
- Das Manifest und die Symbole aus der Story „Web-App installieren und
  anmelden“ sind da (Abschnitt 1).

## Festlegungen

- Ordner: `apk/`, ein eigenständiges Gradle-Projekt. Es importiert nichts aus
  `Frontend-Web` oder `Backend`.
- Bibliothek: `com.google.androidbrowserhelper:androidbrowserhelper` 2.8.0
  (im Quellstand des Projekts gefunden; vor dem Bau prüfen, ob sie so
  veröffentlicht ist). Daraus folgt `minSdk` 24 (Android 7) und `compileSdk` 36.
- Die Domain steht nicht im Repository. Der Build bekommt sie als
  Gradle-Eigenschaft `storyGameHost`; fehlt sie, bricht er mit klarer Meldung ab.
- Der Signaturschlüssel und seine Passwörter stehen nie im Repository.
- Die App fordert keine Berechtigungen für Kamera, Standort oder
  Benachrichtigungen an.

## Abschnitte

### 1. Manifest und Symbole im Frontend

- Ziel: Das Frontend beschreibt sich als installierbare App. Gleiche Arbeit wie
  in der Story „Web-App installieren und anmelden“, also nur einmal machen.
- Dateien: `Frontend-Web/public/manifest.webmanifest`,
  `Frontend-Web/public/icons/` (192, 512 und 512 „maskable“, dazu 180 für das
  iPhone), `Frontend-Web/index.html`.
- Inhalt: Name, Kurzname, `start_url: "/"`, `display: "standalone"`, Farben aus
  `tokens.css`. Kein Service Worker.
- Test zuerst: Test unter `Frontend-Web/tests`, der Pflichtfelder prüft und
  dass jede genannte Symboldatei existiert.
- Nicht anfassen: Routen, Anmeldung.

### 2. Android-Projekt

- Ziel: `assembleDebug` erzeugt eine APK, die das Online-Spiel öffnet (noch mit
  Browserleiste).
- Dateien: `apk/settings.gradle.kts`, `apk/build.gradle.kts`,
  `apk/gradle.properties`, Gradle-Wrapper, `apk/app/build.gradle.kts`,
  `apk/app/src/main/AndroidManifest.xml`, `apk/app/src/main/res/`,
  Einträge in `.gitignore` (`build/`, `.gradle/`, `local.properties`,
  `*.jks`, `*.keystore`, `*.apk`).
- Kein eigener Kotlin-Code: Die `LauncherActivity` der Bibliothek reicht.
- Prüfung: Build mit Domain gelingt, ohne Domain scheitert er mit der Meldung;
  `lint` ohne Fehler; die Berechtigungen der APK sind geprüft.
- Anhalten und fragen: wenn eigener Kotlin-Code nötig scheint.

### 3. Signatur und Nachweis der Zusammengehörigkeit

- Ziel: Eine signierte APK läuft ohne Browserleiste.
- Die Session erzeugt den Schlüssel mit `keytool` außerhalb des Repositorys und
  übergibt ihn samt Passwort als Datei; der Owner sichert ihn an zwei Orten.
  **Geht er verloren, sind keine Updates mehr möglich**; alle müssten die App
  deinstallieren und neu installieren.
- Dateien: Signatur in `apk/app/build.gradle.kts` (Werte aus
  Umgebungsvariablen), `Frontend-Web/public/.well-known/assetlinks.json` mit
  App-Kennung und SHA-256-Fingerabdruck (beides öffentlich, kein Geheimnis).
- Test zuerst: App-Kennung in `assetlinks.json` und im Gradle-Projekt sind
  gleich. Dazu von Hand: `apksigner verify`, und die Datei ist online als JSON
  abrufbar, nicht als Startseite des Frontends.

### 4. Signierte APK bauen und übergeben

- Ziel: Der Owner bekommt die signierte APK als Datei. Gebaut wird im Container
  der Session; die Werkzeuge kommen von `dl.google.com`.
- Nichts wird hochgeladen: kein Store, kein GitHub-Release, kein
  Actions-Artefakt. Das Repository ist öffentlich, deshalb kommen APK, Schlüssel,
  Passwörter und die echte Domain nie hinein, auch nicht in Commit-Texte.
- Dateiname mit Version; `versionCode` steigt bei jeder Ausgabe.
- Prüfung: `apksigner verify` gelingt; der Bau ist in `apk/README.md` so
  beschrieben, dass er sich wiederholen lässt.

### 5. Integration, Anleitung und Doku

- Auf echten Android-Geräten prüfen: installieren, starten, anmelden, neues
  Spiel, ein Zug, abmelden, Zurück-Taste, Update über eine ältere Version,
  Verhalten ohne Internet.
- Anmeldung besonders ansehen: Die Seite von Auth0 gehört nicht zur App und
  zeigt deshalb voraussichtlich kurz eine Browserleiste; danach muss sie wieder
  verschwinden.
- Kurze Installationsanleitung für Bekannte; `docs/techdocs/operations.md`
  (Bau, Schlüssel, Weitergabe) und `architecture.md` (neuer Baustein).
- `apk/PLAN.md` durch `apk/README.md` ersetzen.

Dimensionen: Oberfläche §1, Konfiguration §2, Sicherheit §3, Betrieb §4, Tests
je Abschnitt, Doku §5; nicht berührt: Persistenz, Fachlogik, API, Migration.

## Risiken

- **Googles Entwickler-Verifizierung:** Google weitet 2027 weltweit aus, dass
  Apps auch außerhalb des Play Stores von registrierten Entwicklern stammen
  müssen. Ohne Registrierung müssten Bekannte einen umständlichen Weg über die
  Entwickleroptionen gehen. Für Hobby-Entwickler gibt es ein kostenloses Konto
  für eine begrenzte Zahl von Geräten. Den genauen Termin für Deutschland und
  die Gerätezahl vor Abschnitt 3 prüfen; Quellen nennen Januar bis März 2027.
  - https://support.google.com/android-developer-console/answer/16561738
  - https://android-developers.googleblog.com/2026/03/android-developer-verification-rolling-out-to-all-developers.html
- **Aufweckzeit:** Im Gratis-Tarif von Render kann das Backend beim ersten
  Aufruf auf sich warten lassen. In einer App wirkt das eher wie ein Fehler.
- **Nutzen:** Auf Android lässt sich auch die Web-App ohne APK installieren.
  Die APK lohnt sich nur, wenn du eine Datei weitergeben willst.

## Entscheidungen

Der Owner hat den Plan freigegeben, ohne einzelne Punkte zu ändern; es gelten
die Vorschläge. Die App-Kennung lässt sich bis zur ersten Weitergabe noch
ändern.

1. **App-Kennung** (später nicht änderbar). Vorschlag:
   `io.github.ukf_hoppmann.storygame`; sie verrät die Domain nicht.
2. **App-Name.** Vorschlag: „Story Game“, wie im Browsertitel.
3. **Weitergabe.** Vorschlag: Datei direkt verschicken. Alternative: Download
   auf der Website, dann kann sie jeder laden.
4. **Google-Entwicklerkonto.** Vorschlag: kostenloses Konto für begrenzte
   Verteilung, falls die Gerätezahl reicht.
5. **Version.** Vorschlag: `apk` wird eine eigene Komponente in
   `.claude-harness/config.toml`, beginnend mit 0.1.0.
6. **Backlog.** Vorschlag: eigene Story „Android-App als APK“ unter dem Epic
   „App: das Spiel als App spielen“, nicht Pflicht für das Epic. Die
   bisherige Entscheidung „Web-App statt nativer App“ wird dort ergänzt.
