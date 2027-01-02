# NEW-app-tablet — Notizen

## State

- Goal/Status: 2027-01-02: umgesetzt und im Browser geprüft; wartet auf die Prüfung am Gerät.
- Next step: Planende Sitzung prüft und führt den Branch zusammen; der Owner prüft am Gerät.
- Open: 2027-01-02: Drehen, geteilter Bildschirm, Tastatur und Aussparungen sind nur am Gerät prüfbar.
- Decided: 2027-01-02: Aufteilung und Verhalten siehe Eintrag „Umsetzung".
- References: `NEW-app-tablet_spec.md`, `apk/design/Tablet.html`.

State confirmed after entry 2027-01-02 — Umsetzung (abc34255ef6a)

## 2027-01-02 — Umsetzung

Branch `claude/app-tablet`.

### Aufbau

- `app/GameFrame`: Kopf, Geschichte, Seite und Leiste stehen bei jeder Breite als
  Geschwister in derselben Reihenfolge; `app/App.css` ordnet sie je
  `data-layout` an. Dadurch hängt ein Umbruch nichts neu ein.
- `ui/layout`: die Höhe zählt ohne Tastatur (größte bei dieser Breite gesehene),
  sonst klappte die zweite Spalte beim Tippen zu.
- In einer Spalte liegt eine schon gezeigte Geschichte unsichtbar hinter der
  Seite, damit offene Liste und Bild beim Verschmälern bleiben.

### Entscheidungen

- „Zurück“ verhält sich wie am Handy: aus jeder Seite eines Spiels zur
  Bibliothek, auch mit offener zweiter Spalte.
- Wird bei zwei Spalten im Feld der Geschichte getippt und das Fenster dann
  schmal, ist die gewählte Seite zu sehen; der Text bleibt.
- „Figur bearbeiten“ deckt bei zwei Spalten nur die zweite ab und fragt nun auch,
  wenn die Leiste weiterwechseln will.
- `Row` aus `NewStory`, `StorySettings` und `World` nicht zusammengelegt: Aufbau
  und Umbruch unterscheiden sich sichtbar. Die helle Erzähl-Blase liegt jetzt in
  `ui.css`.

### Grenzen

- Wird ein Fenster bei gleicher Breite dauerhaft niedriger als 480 (geteilt
  übereinander), bleiben zwei Spalten.
- Dreht man bei offener Tastatur in die Breite, erscheint die zweite Spalte erst
  nach dem Schließen der Tastatur.
