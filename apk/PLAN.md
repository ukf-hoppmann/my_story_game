# Plan: Android-App mit eigener Oberfläche

Stand: 2027-01-01. Anmeldung entschieden, Oberfläche in Besprechung, Umsetzung
noch nicht freigegeben. Ersetzt nach Freigabe die
bisherige Hülle (Trusted Web Activity) in diesem Ordner.

## Ziel

Eine Android-App für Handy und Tablet mit eigener, darauf zugeschnittener
Oberfläche. Sie steckt fest in der APK und spricht direkt mit dem vorhandenen
Backend. Kein Store, kein iPhone. Die Web-Oberfläche bleibt für den Rechner.
Admin-Einstellungen gibt es in der App nicht.

## Ansatz

- **Capacitor mit React und TypeScript.** Die Bildschirme entstehen neu.
  API-Zugriff, Typen, Texte, Icons und Spielablauf kommen aus `Frontend-Web/src`.
- Verworfen: eigene Kotlin-App (alles doppelt), Hülle um die Website (keine
  eigene Oberfläche in der APK).
- Weiter verwendet: App-Kennung, Signaturschlüssel, Symbole,
  `./story-starter apk`, Version `apk` in `docs/VERSION`.
- Die App braucht die Domain des **Backends** (bisher die des Frontends). Sie
  wird beim Bauen mitgegeben und steht nicht im Repository.

## Anmeldung

Entschieden (Owner): über das Backend, mit Rücksprung in die App. Bei Auth0
ändert sich nichts, das Backend ist dort schon als Rücksprung eingetragen.

Auth0, Benutzerkonten und die Sitzungen in der Datenbank bleiben. Neu ist nur,
wie die App ihre Sitzung bekommt und mitschickt:

| | Website | App |
|---|---|---|
| Anmeldeseite | im selben Browser | in einem Browserfenster über der App (Custom Tab) |
| Rückweg | Weiterleitung auf `<Frontend-Domain>` | Link, der die App öffnet, mit Einmal-Code |
| Sitzung | Cookie (`SameSite=Lax`) | App tauscht den Code gegen die Sitzung und schickt sie als Kopfzeile `Authorization` |

Grund: Die App läuft unter eigener Adresse (`https://localhost`) und hat einen
anderen Cookie-Speicher als der Browser. Das Cookie aus der Anmeldung kommt
deshalb nie in der App an.

Sicherheit: Der Einmal-Code gilt kurz und nur einmal. Die App schickt beim Start
den Hash eines Geheimnisses mit und beim Tausch das Geheimnis selbst; ein
abgefangener Link nützt damit niemandem. Die Sitzung liegt verschlüsselt auf
dem Gerät. Der Weg über das Cookie bleibt für die Website unverändert.

**Fingerabdruck:** Das Passwort gibt man nur einmal ein. Die App speichert es
nicht, sondern die Sitzung, geschützt durch den Schlüsselspeicher des Geräts;
Fingerabdruck oder Gerätesperre gibt sie frei. Dafür brauchen Sitzungen der App
eine längere Frist als die der Website (heute 12 Stunden ohne Nutzung,
höchstens 7 Tage). Entschieden: 90 Tage ab der letzten Nutzung. Name und
Passwort füllt bei Bedarf der Passwortmanager des Handys aus.

## Oberfläche

- **Handy:** Leiste unten mit Geschichte, Welt, Ziele, Chronik, Einstellungen;
  schlanker Kopf; Verlauf mit Blasen wie in einem Messenger, Erzählung links,
  eigene Handlungen rechts; Eingabefeld immer erreichbar, auch bei offener
  Tastatur, und wächst bis sechs Zeilen mit.
- **Tablet:** Leiste links; im Querformat stehen Geschichte und Welt oder Ziele
  nebeneinander.
- **Szenenbilder:** Der Bild-Knopf unter einem Abschnitt erscheint nur, wenn das
  Erzeugen eingeschaltet ist, wie auf der Website.
- **Neues Spiel:** vier Schritte (Welt, Figur, Erzählstil, Vorschlag).
- Zurück-Taste, Notch, Schriftgröße und die Aufweckzeit des Backends („Server
  startet …“) sind berücksichtigt.

## Abschnitte

1. **Anmeldung im Backend:** Einmal-Code, Tausch, Sitzung aus der Kopfzeile,
   erlaubte Herkunft der App. Test zuerst; alle Tests zur Cookie-Anmeldung
   bleiben unverändert grün.
2. **Gemeinsamen Code freilegen:** Spielablauf aus `routes/Play` nach
   `features/`; Adresse und Sitzung in `api/client.ts` austauschbar. Reiner
   Umbau: Die Website verhält sich gleich, bestehende Tests bleiben grün.
3. **App-Gerüst mit Anmeldung:** Capacitor-Projekt in `apk/`, an- und abmelden.
   Prüfung: Test-APK auf einem echten Gerät, **bevor** es weitergeht.
4. **Spielen:** Bibliothek und Geschichte mit Eingabe, „Weitererzählen“,
   „Ab hier neu erzählen“ und Szenenbildern.
5. **Neues Spiel:** der Assistent, auf kleine Schritte zugeschnitten.
6. **Welt, Ziele, Chronik, Story-Einstellungen.**
7. **Tablet:** Leiste links und zweispaltige Ansicht.
8. **Integration:** `./story-starter apk` umstellen, alte Hülle entfernen,
   Techdocs, signierte APK, Prüfliste auf echten Geräten.

Jeder Abschnitt hat eigene Tests. Die Ansichten werden zusätzlich im Browser in
Handy- und Tabletgröße geprüft.

Dimensionen: Persistenz §1 (Einmal-Codes), Schnittstellen und Sicherheit §1,
Zustand §2, Oberfläche §3 bis §7, Konfiguration und Betrieb §8, Doku je
Abschnitt; nicht berührt: Spiellogik, Prompts, Modelle.

## Folgen

- Neue Funktionen brauchen zwei Oberflächen: Website und App.
- Änderungen an der Oberfläche brauchen eine neue APK. Das Backend muss ältere
  App-Versionen noch verstehen, bis alle aktualisiert haben.

## Braucht das Ja des Owners

1. Neue Architektur-Regel für `apk/`: Die App darf aus `Frontend-Web/src` nur
   `api`, `features`, `components`, `icons`, `utils` und `i18n` verwenden, keine
   Bildschirme.
2. Die Anmeldung im Backend bekommt den zweiten Weg (Abschnitt 1).
3. Backlog: Ziel und Kriterien der Story „Android-App als APK“ auf die eigene
   Oberfläche ändern, Aufgaben je Abschnitt anlegen.
4. `STORY-029` und `STORY-030` (Web-App auf dem Handy, iPhone): zurückstellen
   oder verwerfen. Vorschlag: zurückstellen.
