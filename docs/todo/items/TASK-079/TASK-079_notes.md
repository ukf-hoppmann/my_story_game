# TASK-079 — Weltwissen überarbeiten: Wünsche sammeln und Verbesserung planen

## State

- Goal/Status: Sammelstelle für Wünsche zum WorldState; Planung noch nicht begonnen. (2026-12-18)
- Next step: Wünsche des Owners sammeln; Planung erst auf Zuruf starten. (2026-12-18)
- Open:
  - Ob `TASK-049` vor oder innerhalb der Überarbeitung umgesetzt wird (2026-12-18)
  - Soll veraltetes Anfangswissen aus dem Prompt verschwinden, aus dem WorldState entfernt oder nur archiviert werden? (2026-12-18)
  - Vergessen und Verlieren (Fakten, Wissen, Gegenstände) sind nach `NEW-vergessen` verschoben; dort stehen auch die offenen Fragen dazu (2026-12-21)
  - Wie stellt man sicher, dass nur relevante Dinge in die Welt kommen (wichtige Fakten, Orte, Gegenstände mit Zukunft), nicht alles Erwähnte? (2026-12-21)
- Decided:
  - Der Eintrag ist nur Sammelstelle, keine Umsetzung. (2026-12-18)
  - Verlieren von Gegenständen und Anwachsen der Welt sind als Wünsche aufgenommen (2026-12-20)
  - Der Owner legt für das Vergessen eine eigene Story an: `NEW-vergessen` übernimmt die Entscheidungen zu Gegenständen und den Vorschlag (b) für Fakten (2026-12-21)
  - Leeres Wissen in der Welt-Ansicht ist Umfang von `TASK-049`, hier nur als Wunsch notiert. (2026-12-18)
- References: NEW-vergessen, TASK-049, TASK-025, TASK-018, TASK-055, TASK-028, TASK-090, STORY-020

State confirmed after entry 2026-12-21 — Vergessen und Verlieren nach NEW-vergessen verschoben (b6f6c58524c7)

## 2026-12-18 — Start der Sammlung

### Discussed

- Beobachtung des Owners: Das Wissen vom Spielanfang steckt weiter im Spiel, auch wenn es nicht mehr relevant ist.
- Codebefund: Weltwissen geht nicht verloren. Entitäten werden nie gelöscht (es gibt kein RemoveEntity), jede Revision ist ein vollständiger Snapshot, alte Revisionen bleiben erhalten. Entfernt werden können nur Fakten (`RemoveFact`) und Beziehungen (`RemoveLink`).
- Der Prompt bekommt nur einen budgetierten Ausschnitt (Standard: 15 Entitäten, 20 Fakten, 10 Ziele; Immer-Rahmen plus ein Hop um Erwähntes). Was nicht erwähnt oder verknüpft ist, fällt aus dem Prompt, bleibt aber im Zustand und in der Welt-Ansicht.
- Verwandte Einträge: `TASK-049` (Wissen/Vergessen/Sichtbarkeit befüllen), `TASK-025` (historische Daten im Kontext), `TASK-018` (verdecktes Wissen im Prompt), `TASK-055` (spezialisierte Extraktion), `TASK-028` (Entitäts-Relevanz bei Initial-Extraction).

### Decided

- Der Eintrag dient als Sammelstelle für Wünsche zum Worldstate, bis die Planung beginnt.

### Open

- Wie mit veraltetem Anfangswissen umzugehen ist (ausblenden, archivieren, entfernen).

## Gesammelte Wünsche

- Veraltetes Anfangswissen soll nicht dauerhaft im Weltzustand bleiben, wenn es nicht mehr relevant ist (Owner, 2026-12-18).
- Die Welt-Ansicht zeigt im Abschnitt „Wissen“ immer „0 gewusst · 0 vergessen“ / „Noch kein Wissen erfasst“, weil das Backend keine Wissenseinträge anlegt. Siehe `TASK-049` (Owner, 2026-12-18).
- Weltwissen (Fakten) und Gegenstände sollen auch wieder verloren gehen können, weil sich mit der Zeit recht viel ansammelt (Owner, 2026-12-20).

## 2026-12-18 — Wissen bleibt leer, Bezug zu TASK-049

### Discussed

- Owner sah in der Welt-Ansicht den Abschnitt „Wissen“ dauerhaft leer („0 gewusst · 0 vergessen“).
- Codebefund: `GrantKnowledge` wird außerhalb der Domäne nirgends erzeugt; es gibt keine Vergessen-Operation; neue Fakten sind pauschal `public`. Das ist der Umfang von `TASK-049` (Status Open, Priorität Normal). Die Welt-Ansicht zeigt bewusst bis dahin den Leer-Hinweis.

### Decided

- Die Beobachtung wird hier als Wunsch gesammelt; die Umsetzung gehört zu `TASK-049`, nicht zu diesem Sammel-Task.

### Open

- Ob `TASK-049` in die Überarbeitung des Weltwissens einfließt oder davor einzeln umgesetzt wird (nicht entschieden).

## 2026-12-20 — Verlieren von Wissen und Gegenständen

### Discussed

- Frage des Owners: Ist schon angedacht oder umgesetzt, dass Weltwissen und Items wieder verloren gehen? Anlass: Es sammelt sich mit der Zeit recht viel an.
- Stand im Backlog: `TASK-049` (Open) sieht eine Vergessen-Operation vor, die `forgotten_at` setzt; die Extraktion soll sie vorschlagen können. Das gehört dort zum Befüllen von Wissen und Sichtbarkeit, nicht zu einer Aufräum-Strategie.
- Stand im Code: `forgotten_at` existiert an `KnowledgeEntry` in Domäne, Persistenz, API und Frontend, wird aber nirgends gesetzt. Entfernen geht nur über `RemoveFact` (Tatsache hart löschen) und `RemoveLink` (Beziehung entfernen). Inventar wird aus Besitzbeziehungen abgeleitet, Gegenstände verlieren heißt also eine Besitzbeziehung entfernen. Es gibt keine Regel, wann das geschieht.
- Lücke: Es gibt keine Strategie gegen das Anwachsen der Welt, etwa Relevanzprüfung, Verfall nach Zügen oder Zusammenfassen alter Fakten. Auch `TASK-080` behandelt nur die Trennung von bekanntem und verborgenem Wissen im Prompt.

### Decided

- Das Verlieren von Weltwissen und Gegenständen wird hier als Wunsch gesammelt; umgesetzt wird nichts (Owner, 2026-12-20).

### Open

- Ob zuerst eine Aufräum-Strategie geplant wird oder `TASK-049` (Vergessen) vorab einzeln umgesetzt wird.
- Ob Gegenstände eigene Regeln brauchen (Verlust im Spiel, Ablegen, Verbrauch) oder ob die Besitzbeziehung genügt.

## 2026-12-20 — Gegenstände: Besitzbeziehung genügt vorerst

### Discussed

- Rückfrage des Owners, was mit „Aufräumstrategie“ gemeint ist. Gemeint sind Wege, wie Wissen und Gegenstände aus dem aktiven Spiel verschwinden: (a) nichts löschen, nur aus dem Prompt ausblenden (heute schon durch das Budget), (b) als vergessen oder abgelegt markieren, aber behalten (`forgotten_at`, Besitzbeziehung beenden), (c) hart entfernen (`RemoveFact`, `RemoveLink`), (d) alte Fakten zu einer Zusammenfassung verdichten.
- Gegenstände: Der Owner will zuerst die Besitzbeziehung nutzen. Mehr kann später kommen und darf nicht verbaut werden.

### Decided

- Gegenstände werden vorerst nur über die Besitzbeziehung behandelt: Verlieren heißt, die Beziehung zu beenden. Eigene Item-Regeln (Verbrauch, Verschleiß und Ähnliches) sind nicht Teil der ersten Umsetzung, die Lösung muss sie aber später zulassen (Owner, 2026-12-20).

### Open

- Welche der Wege (a) bis (d) für Fakten gelten und ob Verlust in der Historie nachvollziehbar bleiben soll.

## 2026-12-21 — Vorschlag (b) für Fakten, Mischung (b)/(c) für Gegenstände

### Discussed

- Wege wie am 2026-12-20: (a) ausblenden, (b) als vergessen oder abgelegt markieren und behalten, (c) hart entfernen, (d) verdichten.
- Fakten und Wissen: (b) als Grundlage. Vorteile: nichts geht verloren, Verlust bleibt nachvollziehbar, `forgotten_at` ist im Modell, in der Persistenz, in der API und im Frontend schon vorgesehen. Nachteil: Der Bestand wächst weiter; ob das für den Prompt reicht, hängt vom Budget und der Auswahl ab. (d) kann später ergänzen.
- Gegenstände: Der Owner sieht eine Mischung aus (b) und (c). Im Code ist (b) das Beenden der Besitzbeziehung und (c) das harte Entfernen mit `RemoveLink`; wann welcher Weg gilt, ist nicht festgelegt.

### Decided

- Für Fakten und Wissen wird (b) als Vorschlag festgehalten, nicht als endgültige Entscheidung (Owner, 2026-12-21).
- Gegenstände werden als Mischung aus (b) und (c) behandelt (Owner, 2026-12-21).

### Open

- Wann bei Gegenständen (b) und wann (c) gilt, etwa abgelegt und wieder aufhebbar gegenüber endgültig weg oder verbraucht.
- Ob Verlust in der Historie nachvollziehbar bleiben soll, besonders bei (c).

## 2026-12-21 — Nur Relevantes extrahieren

### Discussed

- Beobachtung des Owners bei der Klärung von `TASK-090`: Die Extraktion erfasst zu viel. Beispiel: Wer sich mit einem Brotmesser ein Brot schmiert, besitzt das Messer deshalb nicht, solange er es nicht einpackt. In den Logs vom 2026-12-21 legte das Modell etwa ein Hakenmesser einer Händlerin als Besitz an.
- Gewünscht: nur wichtige Fakten, Orte und Gegenstände, die später tatsächlich eine Rolle spielen können.

### Decided

- Owner: Gehört nicht in `TASK-090`, sondern hier in die Sammlung.

### Open

- Wie man Relevanz bestimmt (Prompt-Regeln, Kriterien wie „mitgenommen, erworben, wiederkehrend“, zweiter Prüfschritt). Kandidat für eine Variante im Vergleichs-Tool (`STORY-020`).

## 2026-12-21 — Vergessen und Verlieren nach NEW-vergessen verschoben

### Discussed

- Der Owner will das Vergessen angehen und legt dafür die Story `NEW-vergessen` unter `EPIC-002` an.
- Übertragen sind die Einträge vom 2026-12-20 und 2026-12-21 zum Verlieren von Wissen und Gegenständen, zur Besitzbeziehung, zu den Wegen (a) bis (d) und zum Vorschlag (b) samt Mischung (b)/(c) für Gegenstände.

### Decided

- Das Vergessen und Verlieren wird in `NEW-vergessen` geplant und umgesetzt, nicht mehr hier. Die älteren Einträge bleiben als Verlauf stehen (Owner, 2026-12-21).
- Hier bleiben die Wünsche zum Hineinkommen: nur Relevantes extrahieren (Eintrag „Nur Relevantes extrahieren“) und veraltetes Anfangswissen im Prompt (Eintrag vom 2026-12-18, soweit nicht Vergessen).

### Open

- Ob die verbleibenden Wünsche zum Hineinkommen eine eigene Story brauchen oder in `STORY-020` (Vergleichs-Tool) mitgeklärt werden.
