# EPIC-006 — App: das Spiel als App spielen

## State

- Goal/Status: Eigene Android-App als APK; Web-App und iPhone ruhen (2027-01-01).
- Next step: Aufgaben von `NEW-android-apk` umsetzen.
- Open:
- Decided:
  - Weitergabe an Bekannte ohne Store (2027-01-01)
  - Nur Android, eigene Oberfläche in der APK statt Hülle um die Website (2027-01-01)
  - Admin-Einstellungen gibt es in der App nicht (2027-01-01)
  - `STORY-029` und `STORY-030` zurückgestellt (2027-01-01)
- References: `NEW-android-apk`, `STORY-029`, `STORY-030`, `EPIC-005`

State confirmed after entry 2027-01-01 — Eigene Android-App statt Hülle (7b1c35991b1d)

## 2027-01-01 — Art und Weitergabe der App

### Discussed

- Installierbare Web-App (PWA): Vorteile: nutzt das vorhandene Frontend, läuft
  auf Android, iPhone und Rechner, Weitergabe als Link, Updates sofort für
  alle. Nachteil: Installation über das Browsermenü.
- Native App ohne Store: Android per APK möglich, mit Sicherheitswarnung und
  Updates von Hand. iPhone praktisch nur über ein kostenpflichtiges
  Entwicklerkonto (TestFlight oder Ad-hoc) und damit nicht wirklich ohne
  Apple.
- Empfehlung: installierbare Web-App.

### Decided

- Die App geht ohne Store an Bekannte (Owner).

### Open

- Art der App.
- Welche Geräte die Bekannten nutzen.

## 2027-01-01 — Web-App und Schnitt

### Discussed

- Ausgangslage im Frontend: Viewport und einzelne Regeln für schmale
  Bildschirme sind da, ein Web-App-Manifest fehlt. Die Anmeldung läuft über
  das Backend mit Cookie; auf echten Geräten ist nichts geprüft.
- Vorschlag Story 1: installierbar (Manifest, Symbole, eigenes Fenster),
  Anmelden in der installierten App, Anleitung für Bekannte, Techdocs.
- Vorschlag Story 2: Spielen, neues Spiel und Bibliothek sind auf dem Handy
  gut bedienbar.
- Kein Offline-Betrieb und vorerst kein Service Worker: das Spiel braucht
  ohnehin das Backend, und ein Zwischenspeicher kann alte Stände ausliefern.

### Decided

- Installierbare Web-App; Art der App damit geklärt (offen vom 2027-01-01
  erledigt).

### Open

- Schnitt, Geräte der Bekannten, Einstellungen auf dem Handy.

## 2027-01-01 — Geräte, Admin-Einstellungen und Stories

### Decided

- Zielgeräte: iPhone und Android (offen vom 2027-01-01 erledigt).
- Keine Admin-Einstellungen auf dem Handy (offen vom 2027-01-01 erledigt).
- Die zwei vorgeschlagenen Stories sind angelegt (Schnitt damit erledigt):
  `STORY-029` und `STORY-030`. Das Prüfen der
  installierten App braucht das Spiel online (`EPIC-005`).

## 2027-01-01 — Zusätzliche Android-APK

### Discussed

- TWA (Hülle um die Web-App) gegen Capacitor und eigene Kotlin-App: Nur die
  TWA kommt ohne zweites Frontend und ohne Umbau im Backend aus.

### Decided

- Ergänzung zur Entscheidung „Web-App statt nativer App“: Für Android gibt es
  zusätzlich eine APK als TWA; auf dem iPhone bleibt es bei der Web-App
  (Owner).
- Eigene Story `NEW-android-apk`, nicht Pflicht für das Epic.

## 2027-01-01 — Eigene Android-App statt Hülle

### Decided

- Ersetzt „Installierbare Web-App“ und die APK als Hülle: Es gibt eine Android-App
  mit eigener Oberfläche (Owner). Gründe und Einzelheiten: `NEW-android-apk`.
- `NEW-android-apk` ist Pflicht für das Epic, `STORY-029` und `STORY-030` nicht mehr;
  sie ruhen.
