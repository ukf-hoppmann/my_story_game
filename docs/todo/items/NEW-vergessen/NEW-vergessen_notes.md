# NEW-vergessen — Vergessen und Verlieren: Wissen, Fakten und Gegenstände

## State

- Goal/Status: Story angelegt; Gesprächsstand aus `TASK-079` und `TASK-049` übertragen; Planung beginnt als Nächstes. (2026-12-21)
- Next step: Planung mit dem Owner: Aufteilung in Tasks, Abgrenzung zu `TASK-049`, Regel für (b)/(c) bei Gegenständen. (2026-12-21)
- Open:
  - Vorschlag (b) für Fakten und Wissen (als vergessen markieren, behalten) ist vom Owner noch zu bestätigen (2026-12-21)
  - Wann bei Gegenständen (b) und wann (c) gilt, etwa abgelegt und wieder aufhebbar gegenüber endgültig weg oder verbraucht (2026-12-21)
  - Ob ein Verlust in der Historie nachvollziehbar bleiben soll, besonders bei (c) (2026-12-21)
  - Verhältnis zu `TASK-049`: Kriterium 2 dort (Vergessen-Operation) überschneidet sich mit dieser Story; entweder dorthin verschieben oder dort belassen (2026-12-21)
  - Wie die Extraktion Vergessen und Verlieren zuverlässig vorschlägt (Prompt und Schema) (2026-12-20)
  - Ob später (d) alte Fakten verdichten ergänzt wird (2026-12-20)
- Decided:
  - Gegenstände: vorerst genügt die Besitzbeziehung; weitere Regeln können später kommen und dürfen nicht verbaut werden (Owner, 2026-12-20)
  - Gegenstände werden als Mischung aus (b) und (c) behandelt (Owner, 2026-12-21)
  - Die Story liegt unter `EPIC-002`, optional für das Epic (Owner, 2026-12-21)
- References: TASK-079, TASK-049, TASK-018, TASK-080, TASK-090, TASK-025, TASK-028

State confirmed after entry 2026-12-21 — Anlage und Übernahme aus TASK-079 und TASK-049 (fbd2e0f49535)

## 2026-12-21 — Anlage und Übernahme aus TASK-079 und TASK-049

### Discussed

Übernommen aus den Notizen von `TASK-079` (Einträge vom 2026-12-18 bis 2026-12-21) und `TASK-049` (2026-10-14):

- Anlass: Das Wissen vom Spielanfang steckt weiter im Spiel, auch wenn es nicht mehr relevant ist; mit der Zeit sammelt sich recht viel an (Owner, 2026-12-18 und 2026-12-20).
- Codebefund: Entitäten werden nie gelöscht (kein RemoveEntity). Jede Revision ist ein vollständiger Snapshot, alte Revisionen bleiben erhalten. Entfernt werden können nur Fakten (`RemoveFact`) und Beziehungen (`RemoveLink`).
- Der Prompt bekommt nur einen budgetierten Ausschnitt (Standard: 15 Entitäten, 20 Fakten, 10 Ziele; Immer-Rahmen plus ein Hop um Erwähntes). Was nicht erwähnt oder verknüpft ist, fällt aus dem Prompt, bleibt aber im Zustand und in der Welt-Ansicht.
- `forgotten_at` existiert an `KnowledgeEntry` in Domäne, Persistenz, API und Frontend, wird aber nirgends gesetzt. `GrantKnowledge` wird außerhalb der Domäne nirgends erzeugt, eine Vergessen-Operation gibt es nicht (`TASK-049`).
- Inventar wird aus Besitzbeziehungen abgeleitet; Gegenstände verlieren heißt also die Besitzbeziehung entfernen. Es gibt keine Regel, wann das geschieht.
- Wege, wie etwas aus dem aktiven Spiel verschwindet: (a) nichts löschen, nur aus dem Prompt ausblenden (heute schon durch das Budget), (b) als vergessen oder abgelegt markieren, aber behalten (`forgotten_at`, Besitzbeziehung beenden), (c) hart entfernen (`RemoveFact`, `RemoveLink`), (d) alte Fakten zu einer Zusammenfassung verdichten.
- Fakten und Wissen, Vorschlag (b): Nichts geht verloren, Verlust bleibt nachvollziehbar, das Feld ist im Modell, in der Persistenz, in der API und im Frontend schon vorgesehen. Nachteil: Der Bestand wächst weiter; ob das für den Prompt reicht, hängt vom Budget und der Auswahl ab. (d) kann später ergänzen.
- Gegenstände: Der Owner will zuerst die Besitzbeziehung nutzen und sieht eine Mischung aus (b) und (c). Mehr kann später kommen und darf nicht verbaut werden.
- Nicht Teil dieser Story: Was überhaupt in die Welt aufgenommen wird (nur Relevantes extrahieren, z. B. das Hakenmesser einer Händlerin als Besitz). Das bleibt als Wunsch in `TASK-079`, Kandidat für das Vergleichs-Tool (`STORY-020`).
- Nicht Teil dieser Story: Trennung von bekanntem und verborgenem Wissen im Prompt (`TASK-018`, `TASK-080`).

### Decided

- Der Owner legt für das Vergessen eine eigene Story an und überträgt das bisher Besprochene dorthin (2026-12-21).
- Gegenstände: Besitzbeziehung genügt vorerst; Mischung aus (b) und (c); später erweiterbar (siehe Kopf).
- Fakten und Wissen: (b) ist ein Vorschlag, noch keine Entscheidung.

### Open

- Siehe Kopf.
