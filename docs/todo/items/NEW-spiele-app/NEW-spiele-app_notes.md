# NEW-spiele-app — App: das Spiel als App spielen

## State

- Goal/Status: Das Spiel wird eine installierbare Web-App; Planung läuft (2027-01-01).
- Next step: Schnitt in zwei Stories bestätigen und anlegen.
- Open:
  - Schnitt: Installieren und Anmelden / Bedienung auf dem Handy (2027-01-01)
  - Welche Geräte die Bekannten nutzen (2027-01-01)
  - Ob die Einstellungen (Admin) auf dem Handy bedienbar sein müssen (2027-01-01)
- Decided:
  - Weitergabe an Bekannte ohne Store (2027-01-01)
  - Installierbare Web-App statt nativer App (2027-01-01)
- References: `EPIC-005`

State confirmed after entry 2027-01-01 — Web-App und Schnitt (9e550c0b8737)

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
