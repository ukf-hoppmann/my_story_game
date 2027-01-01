# NEW-app-spielen — Bibliothek und Spielen (Spec)

Entwurf: `Bibliothek`, `Geschichte`, `Eingabe`, `Szenenbild`, `Bild-gross`.
Ablauf: `usePlaySession` und die Hooks aus `Frontend-Web/src/features/play`.

## Rahmen

- Bibliothek als Start nach dem Entsperren: zuletzt gespielte Geschichte oben,
  darunter aktive Geschichten und Entwürfe. Menü mit Name, Schriftgröße, Version
  und „Abmelden“. „Neue Geschichte“ führt zur Strecke von `NEW-app-neues-spiel`.
- Rahmen eines Spiels: Kopf mit Zurück, Name und Zug, Leiste unten mit Geschichte,
  Welt, Ziele, Chronik, Stil. Ziele fehlt, wenn Quests aus sind, Stil bei
  Entwürfen. Seiten, die noch nicht gebaut sind, zeigen einen Platzhalter in
  `screens/<Ansicht>/`; so stören sich die folgenden Aufgaben nicht.
- Ein Entwurf lässt sich aus der App starten wie auf der Website.

## Verlauf

- Erzählung links in hellen Blasen mit Zug-Nummer, eigene Handlung rechts. Kein
  Umschalter auf Fließtext. Zusammengesetzte Abschnitte (`passages`) bleiben eine
  Blase, das Weitererzählen ist darin als Trennung erkennbar.
- Unter dem Abschnitt „Ab hier neu erzählen“ und, nur wenn Szenenbilder
  eingeschaltet sind, der Bild-Knopf. Regeln wie auf der Website.
- Beim Öffnen und bei einem neuen Zug steht der Verlauf am neuesten Ende; wer
  hochgescrollt hat, wird nicht weggerissen. Lange Verläufe bleiben flüssig
  (Prüfung mit 200 Zügen).
- Laufender Zug: Handlung sofort als Blase, darunter Anzeige „erzählt …“.
  Gescheitert: Meldung und Wiederholen wie auf der Website. Kommt die App aus dem
  Hintergrund, fragt sie den Stand sofort neu ab.
- Ende einer Quest als Karte im Verlauf wie auf der Website.

## Eingabe

- Feld wächst bis sechs Zeilen, danach scrollt es innen. Leer: Knopf „Weiter“,
  mit Text: Senden. Zeilenumbruch mit der Eingabetaste der Tastatur, gesendet
  wird nur über den Knopf.
- Die Tastatur schiebt Eingabe und Verlauf hoch; die untere Leiste blendet dabei
  aus.
- „Vorschläge“ öffnet die Liste; ein Vorschlag landet im Feld. Anzahl stimmt, ohne
  Vorschläge fehlt der Knopf.
- „Ab hier neu erzählen“ zeigt über dem Feld, worauf es sich bezieht, mit Abbrechen.
- Ein ungesendeter Text übersteht das Beenden der App (je Spiel gespeichert).

## Szenenbilder

Im Verlauf als Bildnachricht beim passenden Zug; antippen öffnet groß mit Zoom,
Wischen zwischen den Versionen und „Entfernen“ mit Rückfrage. Bilder werden
geladen, wenn sie in Sicht kommen.
