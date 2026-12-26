# TASK-122 — Play-Ansicht in eigenständige Teile zerlegen (Spec)

| Teil | Art | Aufgabe |
|---|---|---|
| Laufender Zug | Hook | verfolgt die Eingabe, bis der Zug fertig oder gescheitert ist; meldet „fertig“ einmal |
| Neu erzählen | Hook | gemerkte Eingabe, Abbrechen, Absenden |
| Lesefenster | Hook | Scrollposition und sichtbarer Zug |
| Gemerkte Wahl | Hook | liest und speichert eine Einstellung im Browser |
| Navigation | Komponente | ein Eintrag, viermal benutzt |
| Eingabe | Komponente | Textfeld, Absenden, „Weiter“, Vorschläge, Hinweis und Fehler zum Neu-Erzählen |
| Geschichte als Text, Chronik | Komponenten | nur Anzeige, wie `ChatFeed` |

- `Play.tsx` lädt das Spiel, setzt die Teile zusammen und wählt die Ansicht.
- Bedienung und Aussehen bleiben gleich. Die Testfälle in `Play.test.tsx` bleiben inhaltlich unverändert; jeder Teil bekommt eigene Tests.
- Die zwei Lint-Warnungen (`setState` im Effect) entfallen.
