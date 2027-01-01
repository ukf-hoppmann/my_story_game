# NEW-app-fingerabdruck — Entsperren per Fingerabdruck (Spec)

Entwurf: `apk/design/Entsperren.html`.

## Verhalten

- Gespeicherte Anmeldung vorhanden: Beim Start der App und nach mehr als 15
  Minuten im Hintergrund erscheint der Sperrbildschirm und sofort die Abfrage von
  Android (Fingerabdruck oder Gesicht, sonst PIN, Muster, Passwort des Geräts).
- Während der Sperre ist kein Spielinhalt zu sehen; die Ansicht und ungesendete
  Eingaben sind danach wieder da. Der Token ist während der Sperre nicht im
  Speicher der Oberfläche.
- Abbruch: Sperrbildschirm bleibt, der große Knopf fragt erneut.
- „Mit Passwort anmelden“: startet die normale Anmeldung. Die alte Sitzung wird
  erst ersetzt, wenn die neue steht.
- Gerät ohne Sperre oder Android unter 11: keine Abfrage, die Sitzung liegt wie
  in `NEW-app-geruest` verschlüsselt. Wird später eine Gerätesperre eingerichtet,
  wechselt die App beim nächsten Start auf den geschützten Schlüssel.
- Der Schlüssel ist ungültig (Gerätesperre entfernt): Sitzung löschen,
  Startseite mit „Bitte melde dich neu an“.
- Der Wechsel in das Anmeldefenster zählt nicht als Hintergrund.

## Umsetzung

- Schlüsselpaar RSA 2048 im Android Keystore, nur zum Entschlüsseln, OAEP mit
  SHA-256 und MGF1 mit SHA-1 (Vorgabe des Keystore). Mit dem öffentlichen
  Schlüssel lässt sich nach der Anmeldung ohne Abfrage speichern.
- Ab Android 11: `setUserAuthenticationRequired(true)` mit 30 Sekunden
  Gültigkeit und `AUTH_BIOMETRIC_STRONG | AUTH_DEVICE_CREDENTIAL`; Abfrage mit
  `androidx.biometric.BiometricPrompt` und denselben Arten. `load` fragt ab und
  entschlüsselt.
- `SessionVault.load` meldet zusätzlich, ob abgebrochen wurde, statt `null`
  (nichts gespeichert) zu liefern.

## Tests

Sperre, 15 Minuten, Abbruch, ungültiger Schlüssel, Passwortweg und Wiederherstellen
der Ansicht mit Test-Doubles; die Entscheidung, welcher Schlüssel gilt, als eigene
geprüfte Funktion im Plugin (JUnit).

**Halt nach dieser Aufgabe:** Der Owner prüft auf seinem Gerät Anmelden,
Rücksprung, Passwortmanager, Entsperren und Abmelden. Springt Chrome nach der
Anmeldung nicht in die App zurück, ist die vorgesehene Abhilfe eine Seite des
Backends mit dem Knopf „Zurück zur App“ statt der Weiterleitung.
