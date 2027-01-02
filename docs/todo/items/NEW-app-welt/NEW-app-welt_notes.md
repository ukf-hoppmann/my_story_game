# NEW-app-welt — Notizen

## State

- Goal/Status: 2027-01-02: fertig und geprüft (Typen, Lint, Tests, Bau, Bedienung im Browser, Vergleich mit der Website); wartet auf die Prüfung am Gerät.
- Next step: Owner prüft am Handy; danach bestätigen.
- Open: 2027-01-02: Zurück-Geste und Tastatur beim Bearbeiten sind nur am Gerät prüfbar.
- Decided: 2027-01-02: Abweichungen vom Entwurf siehe Eintrag „Umsetzung".
- References: `NEW-app-welt_spec.md`, `apk/design/`.

State confirmed after entry 2027-01-02 — Umsetzung (14bf0d4371dc)

## 2027-01-02 — Umsetzung

Stand 2027-01-02, Branch `claude/app-welt`.

### Abweichungen vom Entwurf `Welt`

- Kopf und Leiste gehören dem Rahmen eines Spiels (Titel ist der Name der
  Geschichte, nicht „Welt“).
- Unter „Figuren“ stehen Wesen und Gruppen unter „Wesen & Gruppen“; die Spec
  nennt nur vier Reiter.
- Die Spielerfigur steht mit ihrem Namen und der Marke „Du“ in der Liste.
- Die kurze Angabe ist die Beschreibung; fehlt sie, die Merkmale wie auf der
  Website (Ort, Zustände, Anzahl der Anwesenden).
- Historie, Filter, Weltregeln und Detailseiten zeigt der Entwurf nicht.

### Abweichungen von der Website

- Statt der Tabelle „Wissen“: je Fakt die Figuren, je Figur die Fakten.
- Kein Balken je Wissenseintrag; „gelernt“ und „vergessen“ stehen als Text, der
  Regler „Wissensstand bei“ steht im Abschnitt „Wissen“ der Detailseite.
- Die Reiter tragen keine Anzahl.
- Fakten und ihre Betreffenden haben eine eigene Detailseite.

### Ungeprüft

- Am Gerät: Zurück-Geste, Bildschirmtastatur im Bearbeiten, Sperre über dem
  Bearbeiten.
