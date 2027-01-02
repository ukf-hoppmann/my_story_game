# NEW-app-neues-spiel — Notizen

## State

- Goal/Status: 2027-01-02: fertig und geprüft (Typen, Lint, 152 Tests, Bau, Bedienung im Browser); wartet auf die Prüfung am Gerät.
- Next step: Owner prüft am Handy; danach bestätigen.
- Open: 2027-01-02: Tastatur und Bilder in der APK sind nur am Gerät prüfbar.
- Decided: 2027-01-02: Abweichungen vom Entwurf siehe Eintrag „Umsetzung".
- References: `NEW-app-neues-spiel_spec.md`, `apk/design/`.

State confirmed after entry 2027-01-02 — Umsetzung (6822737c4962)

## 2027-01-02 — Umsetzung

### Umsetzung (2027-01-02)

Die vier Schritte liegen in `apk/src/screens/NewStory/`, Texte in
`apk/src/i18n/newStory.json`. Geteilter Code der Website ist unverändert.

### Abweichungen vom Entwurf

- Auswahlen zeigen die Namen aus dem Katalog wie die Website
  (`formatOptionLabel`), also englisch („Teen“, „Third Person Limited“) statt
  der deutschen Beispiele des Entwurfs.
- Kopf ist die `TopBar` der App (mit Fläche und Linie, kleinere Schrift).
- Zusätzlich, weil die Website diese Angaben hat: Erklärung zu Ich-Charakter
  und Regie, Zeichenzahl der Prämisse, längere Texte bei Quests und
  „Dialoglastig“, je Figur im Vorschlag Angaben und „Angaben zu …“, an der
  Hauptquest „Hauptquest bearbeiten“.
- Geschlecht (Steckbrief) und Anzahl einer Etappe öffnen die Auswahl von
  Android statt einer Liste von unten: Es sind die Felder der Website
  (`ProfileFields`, `StageFields`).

### Entscheidungen

- Beim Verlassen mit Eingaben fragt die App: „Entwurf behalten“ oder „Entwurf
  verwerfen“; Zurück bleibt im Assistenten.
- Während Vorschlag oder Geschichte erstellt werden, tut die Zurück-Taste
  nichts, damit nichts doppelt abgeschickt wird und keine Antwort ins Leere
  geht.

### Für später

- Die Erzähltext-Blase der Eröffnung steht in `Play.css` und in `NewStory.css`;
  sie könnte nach `apk/src/ui/` ziehen.
- Ungeprüft: Gerät, Bildschirmtastatur, Androids eigene Schriftvergrößerung
  (im Browser über die Grundschrift auf 130 % nachgestellt).
