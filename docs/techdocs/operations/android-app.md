# Android-App (APK)

Die App mit eigener Oberfläche ist im Aufbau: Man kann **anmelden, entsperren,
eine Geschichte wählen und spielen**. Neue Geschichten anlegen sowie Welt,
Ziele, Chronik und Stil gibt es noch nur auf der Website. Die APK hat dieselbe Kennung wie die frühere Hülle um die Website und
ersetzt sie beim Installieren.

Sie braucht Internet und Android 8 oder neuer. Für das iPhone gibt es keine APK;
dort wird die Web-App über Safari zum Home-Bildschirm hinzugefügt.

## Bauen

```bash
./story-starter apk --host <Backend-Domain> --keystore <Pfad zum Schlüssel>
```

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

Neue Geschichten legt man mit dieser Ausgabe noch auf der Website an.

1. Die Datei `story-game-…-release.apk` auf das Android-Handy laden.
2. Die Datei antippen. Android fragt, ob die App, mit der du sie geöffnet hast
   (z. B. Dateien oder der Messenger), Apps installieren darf: erlauben.
3. „Installieren“ antippen. Eine Warnung zu unbekannten Apps ist normal.
4. „Story Game“ öffnen und „Anmelden“ antippen. Die Anmeldeseite erscheint in
   einem Fenster über der App.
5. Beim nächsten Start: Finger auf den Sensor legen (ab Android 11 mit
   Gerätesperre). „Mit Passwort anmelden“ geht immer.
6. Updates: die neue Datei ebenso installieren; die alte App nicht löschen.

Nach längerer Pause des Servers kann der erste Aufruf etwa eine Minute dauern;
die App zeigt dann „Server startet …“.

## Prüfliste auf echten Geräten

1. Installieren und starten: eigenes Symbol, Name „Story Game“.
2. Anmelden: Fenster über der App, danach die Liste „Geschichten“.
3. App schließen und neu öffnen: ab Android 11 mit Gerätesperre wird
   entsperrt, sonst ist man direkt angemeldet.
4. Entsperren abbrechen: Die App bleibt gesperrt; „Mit Passwort anmelden“
   führt zur Anmeldeseite.
5. Länger als 15 Minuten im Hintergrund: Die App ist wieder gesperrt.
6. Abmelden: Danach fragt die Anmeldung wieder nach dem Passwort.
7. Update über die ältere Version (auch über die frühere Hülle, mit demselben
   Schlüssel signiert): installiert ohne Löschen.
8. Ohne Internet: verständliche Meldung, nach Rückkehr der Verbindung nutzbar.
9. Eine Geschichte öffnen und eine Handlung senden; während erzählt wird, die
   App wechseln und zurückkommen.
10. Mit offener Tastatur wächst das Feld bis sechs Zeilen und bleibt sichtbar.
11. Zurück-Taste: schließt Listen, führt zur Bibliothek, verlässt die App.
12. Szenenbild erzeugen, groß ansehen, zoomen, wischen, entfernen.
