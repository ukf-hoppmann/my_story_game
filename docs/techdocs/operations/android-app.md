# Android-App (APK)

Die App hat eine eigene, auf Handy und Tablet zugeschnittene Oberfläche: eine
Geschichte anlegen und spielen, Szenenbilder, Welt, Ziele, Chronik und Stil. Die
Admin-Einstellungen gibt es nur auf der Website. Die APK hat dieselbe Kennung
wie die frühere Hülle um die Website und ersetzt sie beim Installieren.

Sie braucht Internet und Android 8 oder neuer. Für das iPhone gibt es keine APK;
dort wird die Web-App über Safari zum Home-Bildschirm hinzugefügt.

## Bauen

```bash
./story-starter apk --host <Backend-Domain> --keystore <Pfad zum Schlüssel>
```

Die fertige APK liegt danach in `apk/releases/`.

Voraussetzungen und Optionen:
[Story-Starter](story-starter.md#android-app-bauen-apk). Bau von Hand und
Version für ein Update: [apk/README.md](../../../apk/README.md).

## Was online sein muss

Das Backend mit der Anmeldung für die App (ab Version 0.16.0,
[Render](render.md)). Seine Domain wird fest in die APK eingebaut.

## Signaturschlüssel

Der Owner verwahrt `story-game.keystore` und das Passwort an zwei getrennten
Orten, außerhalb des Repositorys. **Ohne den Schlüssel sind keine Updates
möglich:** Alle müssten die App deinstallieren und neu installieren.

## Weitergabe

Die signierte APK wird direkt als Datei verschickt. Kein Store, kein
GitHub-Release, kein Download auf der Website.

**Googles Entwickler-Verifizierung** (Stand 2027-01-01): Seit dem 30.09.2026
gilt sie in Brasilien, Indonesien, Singapur und Thailand zunächst für
Installationen aus teilnehmenden Stores. 2027 wird sie weltweit auf alle Apps
auf zertifizierten Geräten ausgeweitet; ein Datum für Deutschland nennt Google
nicht. Dann lässt sich eine nicht registrierte App nur noch über einen
umständlichen Weg in den Entwickleroptionen installieren oder aktualisieren.
Abhilfe ist ein kostenloses Konto „Limited Distribution“: bis 50 Geräte, ohne
Ausweis; es braucht ein Google-Konto mit zweistufiger Anmeldung und ein
Zahlungsprofil mit Name und Anschrift. Dort wird die App mit der Kennung
`io.github.ukf_hoppmann.storygame` registriert. Quellen:
[Überblick](https://developer.android.com/developer-verification),
[Limited Distribution](https://developer.android.com/developer-verification/guides/limited-distribution).

## Anleitung für Bekannte

1. Die Datei `story-game-…-release.apk` auf das Android-Handy oder -Tablet
   laden.
2. Die Datei antippen. Android fragt, ob die App, mit der du sie geöffnet hast
   (z. B. Dateien oder der Messenger), Apps installieren darf: erlauben.
3. „Installieren“ antippen. Eine Warnung zu unbekannten Apps ist normal.
4. „Story Game“ öffnen und „Anmelden“ antippen. Die Anmeldeseite erscheint in
   einem Fenster über der App.
5. „Neue Geschichte“ antippen oder eine aus der Liste öffnen.
6. Beim nächsten Start: Finger auf den Sensor legen (ab Android 11 mit
   Gerätesperre). „Mit Passwort anmelden“ geht immer.
7. Updates: die neue Datei ebenso installieren; die alte App nicht löschen.

Nach längerer Pause des Servers kann der erste Aufruf etwa eine Minute dauern;
die App zeigt dann „Server startet …“.

## Prüfliste auf echten Geräten

**Installieren und anmelden**

1. Installieren über die vorhandene Version (auch über die frühere Hülle, mit
   demselben Schlüssel signiert): ohne Löschen; eigenes Symbol, Name
   „Story Game“, Genre-Bilder und Schriften sind da.
2. Anmelden: Fenster über der App, der Passwortmanager füllt aus, danach die
   Liste „Geschichten“.

**Neue Geschichte**

3. Alle vier Schritte mit Bildschirmtastatur; Genre-Karten wischen, Auswahlen
   als Liste, „Beginnen“ öffnet das Spiel.
4. Zurück-Geste mitten drin: ein Schritt zurück, beim ersten die Frage, ob der
   Entwurf bleibt.

**Spielen**

5. Handlung senden, während des Erzählens die App wechseln und zurückkommen.
6. Mit offener Tastatur wächst das Feld bis sechs Zeilen und bleibt sichtbar;
   die untere Leiste blendet aus.
7. Vorschläge, „Ab hier neu erzählen“, ungesendeten Text tippen, App beenden
   und wieder öffnen: Der Text ist noch da.
8. Szenenbild erzeugen (wenn eingeschaltet), groß ansehen, mit zwei Fingern
   zoomen, wischen, entfernen.
9. Welt: Einträge und Verweise antippen, eine Figur bearbeiten und speichern.
10. Ziele: prüfen, Etappen ändern, aufgeben, neue Hauptquest starten.
11. Chronik lesen; unter Stil etwas ändern, „Übernehmen“, und beim Verlassen
    ohne Übernehmen die Rückfrage.

**Sperre, Netz, Darstellung**

12. App schließen und öffnen, und länger als 15 Minuten im Hintergrund: Sperre;
    darunter ist nichts zu sehen, danach ist alles noch da. Abbrechen und
    „Mit Passwort anmelden“ gehen.
13. Zurück-Taste: schließt Listen und Bilder, führt zur Bibliothek, verlässt
    dort die App.
14. Ohne Internet: verständliche Meldung; nach Rückkehr der Verbindung nutzbar.
15. Android-Schriftgröße auf 130 %: nichts ist abgeschnitten.
16. Systemleisten und Aussparung verdecken nichts. Drehen und geteilter
    Bildschirm (am Tablet zwei Spalten): Seite, Lesestelle und Eingaben
    bleiben.
17. Abmelden: Danach fragt die Anmeldung wieder nach dem Passwort, und vom
    alten Konto ist nichts mehr da.
