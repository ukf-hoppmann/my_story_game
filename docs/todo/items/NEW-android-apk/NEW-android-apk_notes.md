# NEW-android-apk — Android-App als APK

## State

- Goal/Status: Android-App mit eigener Oberfläche; Aufgaben, Specs und Plan stehen, Umsetzung läuft (2027-01-01).
- Next step: Owner geht die Prüfliste am Gerät durch (Anmeldung, Fingerabdruck, Spielen, Update mit dem echten Schlüssel); danach Aufgaben bestätigen, `apk/PLAN.md` und `apk/design/` entfernen.
- Open:
  - Owner prüft Anmelden und Entsperren am Gerät, nach `NEW-app-fingerabdruck` (2027-01-01)
  - Oberfläche auf echtem Android noch nicht gesehen; im Emulator stürzt die WebView ab (2027-01-01)
  - Lücke in react-router-dom laut npm audit, App und Website gemeinsam anheben (2027-01-01)
- Decided:
  - Nur Android, kein iPhone (2027-01-01)
  - Eigene Oberfläche in der APK, das Backend bleibt (2027-01-01)
  - Anmeldung über das Backend mit Rücksprung in die App (2027-01-01)
  - Aufbau wie im Entwurf: Leiste unten am Handy, zwei Spalten am Tablet (2027-01-01)
  - Verlauf mit Blasen wie in einem Messenger (2027-01-01)
  - Eingabefeld wächst mit dem Text bis zu einer Grenze (2027-01-01)
  - Anmeldung auf dem Gerät speichern und per Fingerabdruck entsperren (2027-01-01)
  - Kein Bild-Knopf, wenn Szenenbilder aus sind, wie auf der Website (2027-01-01)
  - Anmeldung der App gilt 90 Tage ab der letzten Nutzung (2027-01-01)
  - Passwort nur im Passwortmanager des Handys, nicht in der App (2027-01-01)
  - Alle Ansichten wie im Entwurf `apk/design/` (2027-01-01)
  - Zehn Aufgaben, jede in eigener Sitzung (2027-01-01)
  - Sitzungen der App ohne Admin-Rechte (2027-01-01)
  - `STORY-029` und `STORY-030` zurückgestellt (2027-01-01)
- References: Spec NEW-android-apk_spec.md; apk/PLAN.md, `EPIC-006`

State confirmed after entry 2027-01-02 — Erster Gerätetest und `main` (e1f56b74ff02)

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

## 2027-01-01 — Anmeldung bestätigt, übrige Ansichten

### Discussed

- Neues Spiel in vier Schritten wie auf der Website. Auswahlen mit wenigen
  Werten (Ton, Perspektive usw.) stehen als Zeile und öffnen eine Liste, statt
  alle Werte als Knöpfe zu zeigen. Die Story-Einstellungen nutzen dieselben
  Bausteine.
- Ziele, Chronik und Story-Einstellungen haben den Inhalt der Website.

### Decided

- Anmeldung mit gespeicherter Sitzung, Fingerabdruck und Passwortmanager;
  90 Tage ab der letzten Nutzung (offen vom 2027-01-01 erledigt) (Owner).

### Open

- Bestätigung der übrigen Ansichten und Freigabe der Umsetzung.

## 2027-01-01 — Freigabe, Aufgaben und Specs

### Discussed

- Zuschnitt: Aus acht Abschnitten werden zehn Aufgaben, weil der Fingerabdruck
  und die Seite „Welt“ je eine eigene Sitzung füllen.
- Technische Festlegungen beim Schreiben der Specs, mit Grund:
  - `prompt=login` bei Anmeldungen der App: Sonst meldet Auth0 nach dem Abmelden
    still wieder an. Außerdem braucht Chrome meist eine Eingabe, bevor eine
    Weiterleitung eine App öffnet.
  - Sitzungen der App tragen keine Rollen: Rollen werden nur beim Anmelden
    gelesen und wären sonst monatelang veraltet.
  - Kein Höchstalter der App-Sitzung: „90 Tage ab der letzten Nutzung“. Folge:
    Ein bei Auth0 gesperrtes Konto bleibt in der App angemeldet, bis die Sitzung
    endet oder in der Datenbank gelöscht wird.
  - Entsperren beim Start und nach 15 Minuten im Hintergrund.
  - Geschützter Schlüssel ab Android 11 mit Gerätesperre, sonst verschlüsselt
    ohne Abfrage.

### Decided

- Der Owner gibt Ansichten und Umsetzung frei; Umsetzung in neuen Sitzungen mit
  Sonnet (offen vom 2027-01-01 erledigt: Ansichten, Ziel und Kriterien).
- `STORY-029` und `STORY-030` sind zurückgestellt: nicht mehr Pflicht für das Epic,
  Priorität „Prospective“ (offen vom 2027-01-01 erledigt).
- Neuer Architektur-Scope `android-app`, zweiter Anmeldeweg im Backend.

### Open

- Prüfung am Gerät des Owners nach `NEW-app-fingerabdruck`.

## 2027-01-01 — Anmeldung im Backend und gemeinsamer Code fertig

### Discussed

- Beide Ergebnisse gegen Spec und Kriterien geprüft und zusammengeführt.
  Ungeprüft bleiben der echte Anbieter mit `prompt=login`, der Sprung aus dem
  Browserfenster in die App und die Website im Browser.
- Regel 10 der Architektur nennt als direkt löschbar nur Sitzungen und
  Anmeldeversuche. Die neue Tabelle `login_handovers` gilt bis zur Entscheidung
  als Teil des Anmeldeversuchs. Vorschlag: die Übergaben dort ausdrücklich nennen.

### Open

- Ergänzung von Regel 10 (Owner).

## 2027-01-01 — Regel 10 ergänzt

### Decided

- Architektur-Regel 10 nennt jetzt auch die Übergaben der App-Anmeldung als direkt
  löschbar (Owner; offen vom 2027-01-01 erledigt).

## 2027-01-01 — App-Gerüst fertig

### Discussed

- Ergebnis gegen Spec und Kriterien geprüft und zusammengeführt. Der Ablauf der
  Anmeldung ist nur mit Test-Doubles geprüft.
- Im Emulator ohne Hardware-Beschleunigung stürzt die WebView ab, laut
  Sitzung auch mit leerer Seite (Android 14 und 15). Installation, Speicher im
  Keystore und Zuordnung der Rücksprung-Adresse liefen dort.
- Capacitor 9 verlangt mindestens Android 8; die alte Hülle lief ab Android 7.

### Open

- Prüfung auf einem echten Gerät nach `NEW-app-fingerabdruck` (Owner).
- `react-router-dom` hat laut `npm audit` eine Lücke; App und Website nutzen
  dieselbe Version. Vorschlag: gemeinsam anheben.

## 2027-01-01 — Fingerabdruck fertig, Halt für die Prüfung am Gerät

### Discussed

- Ergebnis gegen Spec geprüft und zusammengeführt. Wird später eine Gerätesperre
  eingerichtet, wechselt der nächste Start den Schlüssel still; gefragt wird ab
  dem Start danach.
- Im Emulator (Android 14) liefen Schlüsselwechsel, Abfrage mit PIN und der
  ungültige Schlüssel in einem temporären Test. Nicht geprüft: Fingerabdruck,
  Oberfläche, Sprung aus dem Browserfenster.
- Website nach dem Umzug nach `features/` im Browser durchgespielt, gegen das
  Backend mit Test-Doubles für Modell und Anmeldung: Anmelden, neue Geschichte,
  Züge, neu erzählen, Welt, Figur, Ziele, Einstellungen, Abmelden. Ohne Befund.

### Open

- Prüfliste für das Gerät: anmelden mit Passwortmanager und Rücksprung; App
  schließen und per Finger entsperren; Abfrage abbrechen und erneut fragen; mehr
  als 15 Minuten im Hintergrund; „Mit Passwort anmelden“; Gerätesperre entfernen
  und neu einrichten; abmelden.

## 2027-01-01 — Nach `main` zusammengeführt

### Decided

- Der Owner hat den Stand bis `NEW-app-fingerabdruck` für `main` freigegeben;
  Backend 0.16.0, APK 0.2.0, Frontend unverändert 0.12.5 (nur interner Umbau).

## 2027-01-02 — Alte Hülle sofort ablösen

### Decided

- Der Owner will die alte Hülle jetzt entfernen und die neue App über
  `./story-starter apk` bauen, statt erst am Ende. Die Hülle wurde nie endgültig
  ausgegeben, es verliert also niemand eine App. Umsetzung als vorgezogener Teil
  von `NEW-app-integration`.

## 2027-01-02 — Starter baut die neue App

### Discussed

- Ergebnis geprüft und zusammengeführt: `./story-starter apk` baut die neue App,
  `--host` ist die Domain des Backends, die Hülle samt `assetlinks.json` ist
  entfernt. Signierter Lauf mit einem Wegwerf-Schlüssel unter Linux gelungen;
  macOS, Windows und der echte Schlüssel sind ungeprüft.

## 2027-01-02 — Rest der App ohne Halt bauen

### Decided

- Der Owner will die restliche App sofort gebaut haben und prüft am Ende alles
  auf einmal. Der Halt nach dem Fingerabdruck entfällt. Risiko: Zeigt das Gerät
  ein Problem mit Anmeldung oder Rücksprung, wird es erst dann behoben; die
  Spielansichten hängen davon nicht ab.

### Discussed

- Backend 0.16.0 ist online. Gegen das echte Backend geprüft: Start der Anmeldung
  führt mit `prompt=login` zu Auth0, falscher Code und falsches Token ergeben
  401, die App-Herkunft ist erlaubt, ein Fehler springt mit `error=1` in die App.
  Ungeprüft: eine echte Anmeldung mit Konto.
- Der Bau der neuen App gelingt auch mit Java 27 (Linux). Die alte Hülle scheiterte
  beim Owner daran.

## 2027-01-02 — Alle Teile gebaut

### Discussed

- Spielen, neues Spiel, Welt, Ziele/Chronik/Stil, Tablet und Gesamtprüfung sind
  fertig und zusammengeführt; im Browser und mit Tests geprüft, nicht am Gerät.
  Ergebnis je Spec: Notizen von `NEW-app-integration`.
- Ein am selben Tag gefundener Wettlauf ist behoben: Eine beim Entsperren noch
  offene Anfrage wird nach ihrem Fehlschlag neu gestellt.

## 2027-01-02 — Erster Gerätetest und `main`

### Decided

- Owner: Die App lässt sich starten und sieht gut aus; sie soll nach `main`.
  Ausgabe 0.3.0 (5fcd096). Einzelne Punkte der Prüfliste sind noch nicht gemeldet.
