# Android-App (APK)

Diese Seite beschreibt die bisherige Hülle um die Website. Die App mit eigener
Oberfläche ist im Aufbau; ihr Bau steht in [apk/README.md](../../../apk/README.md).

Die App zeigt das Online-Spiel im Vollbild. Sie braucht Internet und einen
passenden Browser (z. B. Chrome). Für das iPhone gibt es keine APK; dort wird
die Web-App über Safari zum Home-Bildschirm hinzugefügt.

## Bauen

```bash
./story-starter apk --host <Frontend-Domain> --keystore <Pfad zum Schlüssel>
```

Voraussetzungen und Optionen:
[Story-Starter](story-starter.md#android-app-bauen-apk). Bau von Hand und
Version für ein Update: [apk/README.md](../../../apk/README.md).

## Was online sein muss

Ohne Browserleiste läuft die App erst, wenn das Frontend mit Manifest und
`assetlinks.json` bereitgestellt ist ([Render](render.md)). Prüfen:

```bash
curl -i https://<Frontend-Domain>/.well-known/assetlinks.json
```

Die Antwort muss `200` mit dem JSON sein, nicht die Startseite des Frontends.

## Signaturschlüssel

Der Owner verwahrt `story-game.keystore` und das Passwort an zwei getrennten
Orten, außerhalb des Repositorys. **Ohne den Schlüssel sind keine Updates
möglich:** Alle müssten die App deinstallieren und neu installieren. Wird ein
neuer Schlüssel erzeugt, muss sein Fingerabdruck in
`Frontend-Web/public/.well-known/assetlinks.json` stehen und das Frontend neu
bereitgestellt werden.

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

1. Die Datei `story-game-…-release.apk` auf das Android-Handy laden.
2. Die Datei antippen. Android fragt, ob die App, mit der du sie geöffnet hast
   (z. B. Dateien oder der Messenger), Apps installieren darf: erlauben.
3. „Installieren“ antippen. Eine Warnung zu unbekannten Apps ist normal.
4. „Story Game“ öffnen und anmelden. Beim Anmelden kann oben kurz eine
   Adresszeile erscheinen.
5. Updates: die neue Datei ebenso installieren; die alte App nicht löschen.

Startet die App nicht richtig, Chrome installieren oder aktualisieren. Nach
längerer Pause kann der erste Aufruf etwa eine Minute dauern.

## Prüfliste auf echten Geräten

1. Installieren und starten: eigenes Symbol, Name „Story Game“.
2. Keine Browserleiste.
3. Anmelden: Während der Anmeldung darf kurz eine Leiste erscheinen, danach
   muss sie weg sein.
4. Neues Spiel anlegen und einen Zug spielen.
5. Abmelden.
6. Zurück-Taste: geht zur vorherigen Seite, am Ende schließt die App.
7. Update über die ältere Version: installiert ohne Löschen.
8. Ohne Internet: verständliche Meldung, nach Rückkehr der Verbindung nutzbar.
