# NEW-app-ziele-chronik-stil — Ziele, Chronik und Story-Einstellungen in der App (Spec)

Entwurf: `Ziele`, `Chronik`, `Stil`. Abläufe: `features/goals`,
`features/storySettings`. Vollständigkeit: `Goals/`, `newQuest/`, `Chronicle.tsx`
und `StorySettings.tsx` unter `Frontend-Web/src/routes/Play/`.

- **Ziele:** offene Hauptquest mit Status, Zeitraum und Etappen mit Fortschritt;
  gezählte Einträge aufklappbar mit „Zählt nicht“; „Noch mal prüfen“ mit Ergebnis
  und Zitat, „Etappen ändern“, „Aufgeben“ mit Rückfrage. Ohne offene Quest: neue
  Hauptquest vorschlagen lassen, ändern, starten, anderer Vorschlag. Beendete
  Quests mit „Wieder öffnen“. Gründe für Sperren stehen dabei.
- Eine laufende Prüfung und ihr Ergebnis überstehen den Wechsel der Seite im Spiel.
- **Chronik:** helle Leseseite mit allen Zusammenfassungen, leerer Zustand.
- **Stil:** Kombinationen, eigene Kombination, übrige Angaben als Zeilen mit Liste,
  Quests. „Übernehmen“ und „Verwerfen“ nur bei Änderungen; Hinweis „gilt ab dem
  nächsten Abschnitt“; Verlassen mit Änderungen fragt nach.
