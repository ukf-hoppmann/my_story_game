# NEW-android-apk — Android-App als APK

## State

- Goal/Status: Statt der Hülle eine App mit eigener Oberfläche für Handy und Tablet; Planung läuft (2027-01-01).
- Next step: Oberfläche besprechen, dann Umsetzung freigeben lassen.
- Open:
  - Passwort in der App speichern oder Passwortmanager des Handys, Vorschlag Passwortmanager (2027-01-01)
  - Dauer der Anmeldung in der App, Vorschlag 90 Tage ab letzter Nutzung (2027-01-01)
  - Szenenbild als Bildnachricht im Verlauf, Entwurf liegt vor (2027-01-01)
  - Ansichten für neues Spiel, Ziele, Chronik, Stil (2027-01-01)
  - Ziel und Kriterien der Story an die eigene Oberfläche anpassen (2027-01-01)
  - `STORY-029` und `STORY-030` zurückstellen (2027-01-01)
- Decided:
  - Nur Android, kein iPhone (2027-01-01)
  - Eigene Oberfläche in der APK, das Backend bleibt (2027-01-01)
  - Anmeldung über das Backend mit Rücksprung in die App (2027-01-01)
  - Aufbau wie im Entwurf: Leiste unten am Handy, zwei Spalten am Tablet (2027-01-01)
  - Verlauf mit Blasen wie in einem Messenger (2027-01-01)
  - Eingabefeld wächst mit dem Text bis zu einer Grenze (2027-01-01)
  - Anmeldung auf dem Gerät speichern und per Fingerabdruck entsperren (2027-01-01)
  - Kein Bild-Knopf, wenn Szenenbilder aus sind, wie auf der Website (2027-01-01)
- References: apk/PLAN.md, `EPIC-006`

State confirmed after entry 2027-01-01 — Bild-Knopf und gespeicherte Zugangsdaten (22a02b52a408)

## 2027-01-01 — Eigene Oberfläche und Anmeldung

### Discussed

- Umfang: Hülle um die Website, App mit eigener Oberfläche am vorhandenen
  Backend oder App ganz ohne Server. Ohne Server müsste das Backend neu
  geschrieben werden, und jeder bräuchte einen eigenen Gemini-Schlüssel.
- Anmeldung über das Backend: Auth0 bleibt unverändert; neu sind Rücksprung,
  Einmal-Code und Sitzung ohne Cookie. App direkt mit Auth0: neue Anwendung bei
  Auth0, Tokenprüfung und Rollen zusätzlich im Backend, Erneuern in der App.
  Empfehlung: über das Backend.
- Anmeldeseite fest in der App: vom Standard RFC 8252 abgeraten.

### Decided

- Nur Android (Owner).
- App mit eigener, auf Handy und Tablet zugeschnittener Oberfläche; das Backend
  bleibt (Owner). Ersetzt die Hülle.
- Anmeldung über das Backend (Owner).

### Open

- Oberfläche; Anpassung der Story; Umgang mit `STORY-029` und `STORY-030`.

## 2027-01-01 — Oberfläche und Fingerabdruck

### Discussed

- Erster Entwurf zeigte die Erzählung als Fließtext ohne Blase; der Owner will
  den gewohnten Aufbau von WhatsApp und Signal.
- Fingerabdruck: Die App speichert nicht das Passwort, sondern die Sitzung,
  verschlüsselt auf dem Gerät. Das Backend beendet Sitzungen heute nach 12
  Stunden ohne Nutzung und spätestens nach 7 Tagen; ohne längere Frist für die
  App müsste man sich trotzdem oft neu anmelden. Vorschlag: 90 Tage ab der
  letzten Nutzung, Website unverändert.
- Eingabefeld: Vorschlag sechs Zeilen, danach scrollt der Text im Feld.
- Szenenbild: Vorschlag als Bildnachricht im Verlauf, Antippen zeigt es groß.

### Decided

- Aufbau der Oberfläche wie im Entwurf (offen vom 2027-01-01 erledigt), aber
  der Verlauf mit Blasen auf beiden Seiten (Owner).
- Das Eingabefeld wächst bis zu einer Grenze (Owner).
- Passwort nur einmal eingeben, danach per Fingerabdruck entsperren (Owner).

### Open

- Dauer der Anmeldung, Szenenbild, übrige Ansichten.

## 2027-01-01 — Bild-Knopf und gespeicherte Zugangsdaten

### Discussed

- Frage des Owners: Kann der Fingerabdruck Benutzername und Passwort einsetzen?
  In der App selbst nicht empfohlen: Ein gestohlenes Passwort gilt überall, eine
  Sitzung lässt sich beenden. Die App kann die Anmeldeseite von Auth0 außerdem
  nicht ausfüllen, weil sie in einem Browserfenster läuft. Der Passwortmanager
  des Handys kann genau das, ohne eigenen Code.

### Decided

- Der Bild-Knopf erscheint nur, wenn das Erzeugen eingeschaltet ist, als Symbol
  unter dem Abschnitt wie auf der Website (Owner).

### Open

- Ob Passwortmanager und gespeicherte Sitzung so genügen.
