# NEW-app-integration — Notizen

## State

- Goal/Status: 2027-01-02: Gesamtprüfung, Behebungen und Doku fertig; wartet auf die Prüfung am Gerät.
- Next step: Owner prüft mit der Prüfliste in `docs/techdocs/operations/android-app.md`; nach der Abnahme `apk/PLAN.md` und `apk/design/` entfernen.
- Open: 2027-01-02: Abweichungen von den Specs und die Frage nach einer Content-Security-Policy, siehe Eintrag „Gesamtprüfung".
- Decided: 2027-01-02: `apk/PLAN.md` und `apk/design/` bleiben bis zur Abnahme (planende Sitzung).
- References: `NEW-app-integration_spec.md`.

State confirmed after entry 2027-01-02 — Gesamtprüfung (4244962a8d49)

## 2027-01-02 — Gesamtprüfung

Geprüft gegen den Code und die laufende App im Browser (360 × 640, 390 × 844,
1280 × 800, Schrift 130 %, Breiten 600, 800, 1024), Geräte-Funktionen ersetzt,
Backend ohne Modell und Datenbank.

### Behoben

- Wurde die Breite geändert (Drehen, geteilter Bildschirm, zwei auf eine
  Spalte), sprang eine hochgescrollte Geschichte weit weg (im Test von Zug 102
  auf Zug 168). Die Lesestelle ist jetzt der Zug an der Oberkante
  (`screens/Play/readingPlace.ts`).
- Ein ohne Netz nicht geladenes Szenenbild blieb auch danach bei „Wird
  geladen …".
- Beim Wechsel auf ein neues Handy (ab Android 12) wären ungesendete Texte der
  App mitgegangen; jetzt geht nichts der App mit.
- „Änderungen verwerfen?" hatte bei „Figur bearbeiten" den Knopf „Abbrechen",
  direkt unter dem Editor mit einem „Abbrechen" anderer Bedeutung; jetzt wie
  unter Stil „Weiter bearbeiten".
- „Eigene Kombination" sah in „Neues Spiel" und unter Stil verschieden aus.
- Lange Quest-Titel brachen bei großer Schrift mitten im Wort.

### Ergebnis je Spec

| Spec | Erfüllt | Abweichend | Nur am Gerät prüfbar |
|---|---|---|---|
| `NEW-android-apk` (gesamt) | Aufbau, gemeinsamer Code, Texte in Du-Form, 44 Pixel, Zurück-Taste, Laden/Fehler/leer, „Server startet …", keine Domain und kein Schlüssel im Repository | Geschlecht im Steckbrief öffnet die Auswahl von Android statt einer Liste von unten | Systemleisten, Notch, Android-Schriftgröße |
| `NEW-app-spielen` | Bibliothek, Rahmen, Verlauf (200 Züge flüssig), Eingabe, Vorschläge, Neu erzählen, Szenenbilder | Wird die App beendet, während ein Senden noch auf die Antwort wartet, ist der Text weg; Entwurfs-Abweichungen in deren Notizen | Tastatur, Zoom mit zwei Fingern, Wischen |
| `NEW-app-neues-spiel` | Vier Schritte, Pflichtangaben mit Grund, kein doppeltes Absenden, Entwurf, Rückfrage, Bilder unter 60 KB | Namen der Auswahlen englisch wie auf der Website | Tastatur |
| `NEW-app-welt` | Reiter, Detailseiten, Verweise, Zurück an dieselbe Stelle, Wissen, Bearbeiten, Hinweis Welt-Tracking | Wesen und Gruppen stehen unter „Figuren" | Zurück-Geste, Tastatur |
| `NEW-app-ziele-chronik-stil` | Ziele samt neuer Hauptquest, Chronik, Stil mit Rückfrage | keine | — |
| `NEW-app-tablet` | Aufteilung je Breite, Drehen erhält Seite, Lesestelle, Eingaben, offene Listen | Wird ein Fenster bei gleicher Breite niedriger als 480, bleiben zwei Spalten | Drehen, geteilter Bildschirm, Aussparungen |
| `NEW-app-fingerabdruck` | Sperre beim Start und nach 15 Minuten, nichts sichtbar oder bedienbar, danach alles da, Abbruch, Passwortweg, ungültiger Schlüssel (Test) | keine | Fingerabdruck, Gesicht, PIN, Schlüssel im Keystore, Rücksprung, Passwortmanager |

Abmelden, Kontowechsel vom Sperrbildschirm und abgelaufene Anmeldung mitten im
Spiel löschen ungesendete Texte, den Entwurf einer neuen Geschichte, geladene
Daten und Bilder.

### Offen

- Ohne Netz melden Senden, Übernehmen und Prüfen „Ein technischer Fehler ist
  aufgetreten und wurde protokolliert", wie die Website; Seiten, die laden,
  sagen „Kein Netz". Eigene Meldung nur auf Wunsch.
- Die App hat keine Content-Security-Policy; keine Spec verlangt eine, die
  Website hat auch keine. Sie wäre ein zusätzlicher Schutz, muss aber am Gerät
  geprüft werden, weil Capacitor eigenes Script in die Seite bringt.
