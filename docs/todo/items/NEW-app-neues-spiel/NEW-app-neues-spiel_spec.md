# NEW-app-neues-spiel — Neues Spiel in der App (Spec)

Entwurf: `Neu-Welt`, `Neu-Figur`, `Neu-Stil`, `Neu-Vorschlag`. Ablauf:
`useWizardFlow` und `features/wizard`. Vollständigkeit: alle Angaben aus
`Frontend-Web/src/routes/Wizard/Wizard.tsx`.

- **Welt:** Genre als Bildkarten zum Wischen; Ton (auch „Kein zusätzlicher Ton“),
  Inhaltsprofil und Erzählperspektive als Zeile, die eine Liste öffnet. Auswahlen
  kommen aus dem Katalog des Backends; ein Genre ohne Bild bekommt eine Karte ohne
  Bild.
- **Figur & Prämisse:** Prämisse mit Zeichenzahl, Ich-Charakter oder Regie, Name
  und Beschreibung, Steckbrief auf eigener Seite, bei Regie mehrere Figuren,
  Handlungsfreiheit.
- **Erzählstil:** fertige Kombinationen, eigene Kombination, Quests an oder aus.
- **Vorschlag:** Eröffnung als Blase, Name der Geschichte, Hauptquest, Figuren mit
  Rolle oder Entfernen, Gegenstände. Texte von Quest und Figuren sind änderbar.
- „Weiter“ ist erst möglich, wenn die Pflichtangaben da sind; der Grund steht
  daneben. Erstellen dauert: Anzeige mit Hinweis, kein doppeltes Absenden.
- Die Zurück-Taste geht einen Schritt zurück. Der Entwurf bleibt erhalten, bis die
  Geschichte beginnt oder verworfen wird; Verlassen fragt nach, wenn etwas
  eingegeben ist.
- Nach „Beginnen“ öffnet sich das Spiel, Zurück führt dann zur Bibliothek.
- Bilder der Genres liegen verkleinert in der APK (höchstens 60 KB je Bild).
