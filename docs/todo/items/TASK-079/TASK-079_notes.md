# TASK-079 — Weltwissen überarbeiten: Wünsche sammeln und Verbesserung planen

## State

- Goal/Status: Sammelstelle für Wünsche zum WorldState; Planung noch nicht begonnen. (2026-12-18)
- Next step: Wünsche des Owners sammeln; Planung erst auf Zuruf starten. (2026-12-18)
- Open:
  - Ob `TASK-049` vor oder innerhalb der Überarbeitung umgesetzt wird (2026-12-18)
  - Soll veraltetes Anfangswissen aus dem Prompt verschwinden, aus dem WorldState entfernt oder nur archiviert werden? (2026-12-18)
  - Vergessen und Verlieren (Fakten, Wissen, Gegenstände) sind nach `STORY-022` verschoben; dort stehen auch die offenen Fragen dazu (2026-12-21)
  - Wie stellt man sicher, dass nur relevante Dinge in die Welt kommen (wichtige Fakten, Orte, Gegenstände mit Zukunft), nicht alles Erwähnte? (2026-12-21)
  - Welche Felder gehören in die feste Ebene? (2026-12-24)
  - Wodurch und wie oft verändert sich eine Figur, und wer bestätigt das? (2026-12-24)
- Decided:
  - Alle Charaktereigenschaften werden beschrieben, nicht nur Charisma; keine Zahlen und keine Proben (Owner, 2026-12-24)
  - Drei Ebenen für Figuren: fest, langsam veränderlich, momentan (Owner, 2026-12-24)
  - Steckbrief und Charakterentwicklung sind Tasks in `NEW-stabile-welt`, nach dem Testspiel (Owner, 2026-12-25)
  - Der Eintrag ist nur Sammelstelle, keine Umsetzung. (2026-12-18)
  - Verlieren von Gegenständen und Anwachsen der Welt sind als Wünsche aufgenommen (2026-12-20)
  - Der Owner legt für das Vergessen eine eigene Story an: `STORY-022` übernimmt die Entscheidungen zu Gegenständen und den Vorschlag (b) für Fakten (2026-12-21)
  - Leeres Wissen in der Welt-Ansicht ist Umfang von `TASK-049`, hier nur als Wunsch notiert. (2026-12-18)
- References: TASK-083, NEW-stabile-welt, NEW-beschreibung-schuetzen, NEW-steckbrief-felder, NEW-steckbrief-spielstart, NEW-figuren-entwicklung, TASK-080, STORY-022, TASK-049, TASK-025, TASK-018, TASK-055, TASK-028, TASK-090, STORY-020

State confirmed after entry 2026-12-25 — Steckbrief und Entwicklung in Tasks überführt (046f971e8e96)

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
- Figuren sollen feste Parameter bekommen können, etwa Alter, Geschlecht, eventuell Charisma und was sonst in ein Rollenspiel gehört, als Anker; nicht jedes Feld passt zu jedem Genre (Owner, 2026-12-24).
- Eine Figur soll sich im Lauf des Spiels verändern können: Wer nur Schlechtes tut, soll nicht als toller Mensch gelten (Owner, 2026-12-24).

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

## 2026-12-21 — Vergessen und Verlieren nach STORY-022 verschoben

### Discussed

- Der Owner will das Vergessen angehen und legt dafür die Story `STORY-022` unter `EPIC-002` an.
- Übertragen sind die Einträge vom 2026-12-20 und 2026-12-21 zum Verlieren von Wissen und Gegenständen, zur Besitzbeziehung, zu den Wegen (a) bis (d) und zum Vorschlag (b) samt Mischung (b)/(c) für Gegenstände.

### Decided

- Das Vergessen und Verlieren wird in `STORY-022` geplant und umgesetzt, nicht mehr hier. Die älteren Einträge bleiben als Verlauf stehen (Owner, 2026-12-21).
- Hier bleiben die Wünsche zum Hineinkommen: nur Relevantes extrahieren (Eintrag „Nur Relevantes extrahieren“) und veraltetes Anfangswissen im Prompt (Eintrag vom 2026-12-18, soweit nicht Vergessen).

### Open

- Ob die verbleibenden Wünsche zum Hineinkommen eine eigene Story brauchen oder in `STORY-020` (Vergleichs-Tool) mitgeklärt werden.

## 2026-12-24 — Fester Steckbrief für Figuren

### Discussed

- Idee des Owners: feste Parameter je Figur (Alter, Geschlecht, eventuell Charisma) als Anker für das Modell; fix und nicht in jedem Genre sinnvoll.
- Stand im Code: Eine Figur hat nur Name, freie Beschreibung, Zustände, Aliase und die Rolle Spieler oder neutral. Alter und Geschlecht gibt es als Felder nicht. Die Beschreibung wird von der Zug-Extraktion überschrieben; im ausgewerteten Lauf (`TASK-083`) blieb von der Grundbeschreibung nichts übrig. Auch das Szenenbild nimmt das Aussehen aus dieser Beschreibung.
- Nutzen: ein Teil, den kein Zug ändern kann. Ergänzt M5 aus `TASK-083` (Beschreibung nicht überschreiben) und hält Erzählung und Bilder gleichmäßig. Verhindert keine Dubletten; das leistet Paket 1 dort.
- Vorschlag Kern, für jedes Genre: Alter, Geschlecht, Aussehen in einem Satz, Rolle oder Beruf, zwei bis drei Charakterzüge. Das Verhältnis zu anderen Figuren gehört in Beziehungen, nicht in den Steckbrief.
- Vorschlag Zusatzfelder je Genre (z. B. Klasse oder Herkunft bei Fantasy), definiert im Prompt-Paket. Erst nach dem Kern.
- Zahlenwerte wie „Charisma 14“: Ein Sprachmodell setzt sie kaum zuverlässig um; Worte wirken eher („überzeugend, aber ungeduldig“). Zahlen lohnen sich erst, wenn die Anwendung damit rechnet, also mit Proben oder Würfeln. Das wäre ein eigenes Vorhaben; das Domänenmodell hält Zustände bisher bewusst frei von Rollenspielmechanik.
- Wer füllt ihn: Spielerfigur im Wizard; andere Figuren schlägt das Modell bei Spielstart vor, der Nutzer ergänzt und bestätigt; neue Figuren im Zug einmalig, danach gesperrt. Züge ändern ihn nie, der Nutzer schon.
- Folgen: neue Felder in Domäne, Datenbank, API und Wizard. `llm-integration` §6b erlaubt bei der Bestätigung heute nur Auswählen und Rollen zuweisen, §6a verbietet erfundene Angaben; fürs Ergänzen und für Vorschläge braucht es eine Regeländerung mit Freigabe.
- Alter als Schutz: Die Vorgabe, dass an romantischen Momenten nur Erwachsene beteiligt sind, steht nur im Genre `romance`. Bei anderen Genres mit Inhaltsprofil `mature` fehlt sie, so auch im ausgewerteten Lauf, in dem kein Alter festgelegt war. Vorschlag: Alter ist Pflicht, und die Vorgabe gilt für jedes Genre: keine Romantik oder Erotik mit Figuren unter 18 oder ohne geklärtes Alter.

### Decided

- Noch nichts.

### Open

- Umfang des Kerns; Zahlenwerte und Proben ja oder nein.
- Reihenfolge: Empfehlung nach Paket 1 aus `TASK-083`, zusammen mit M5. Die Altersvorgabe für alle Genres ist nur Prompt-Text und könnte vorgezogen werden.

## 2026-12-24 — Figuren sollen sich verändern können

### Discussed

- Der Owner hat die Beschreibung überschreibbar gemacht, damit sich eine Figur durch ihr Handeln verändert. Er merkt, dass das Konzept so nicht trägt.
- Befund: Im ausgewerteten Lauf leistet das Überschreiben das nicht. Ersetzt wurde die Beschreibung durch die momentane Haltung, nicht durch eine Entwicklung; frühere Taten gehen dabei verloren.
- Vorschlag, drei Ebenen statt eines Textes:
  1. Fest: Alter, Geschlecht, Aussehen, Herkunft. Nur der Nutzer ändert sie.
  2. Langsam veränderlich: Charakterzüge und Ruf, in Worten.
  3. Momentan: Zustände, die wieder verschwinden.
- Ebene 2 ändert sich nicht durch einen einzelnen Zug, sondern aus gesammelten Taten: Bedeutende Taten werden dauerhafte Fakten, und in größeren Abständen (z. B. beim Szenenwechsel) wird daraus geprüft, ob ein Zug der Figur noch stimmt. Wie andere die Figur sehen, steht in den Beziehungen und kann je Figur verschieden sein.
- Voraussetzung: verlässliche dauerhafte Fakten und keine doppelten Figuren, sonst sammeln sich die Taten beim falschen Eintrag.

### Decided

- Werte wie Charisma werden nur beschrieben (Owner, 2026-12-24). Open from 2026-12-24 (Zahlenwerte und Proben) resolved.
- Erst die stabile Welt (`TASK-083`), dann Steckbrief und Entwicklung (Owner, 2026-12-24).

### Open

- Auslöser und Abstand der Prüfung; ob der Nutzer eine Veränderung bestätigt.

## 2026-12-24 — Drei Ebenen bestätigt

### Discussed

- Der Owner stellt klar: Nicht nur Charisma, sondern alle Charaktereigenschaften werden beschrieben.
- Vorarbeit liegt in anderen Items: `NEW-beschreibung-schuetzen` trennt Beschreibung und Momentanes, `NEW-stabile-welt` sorgt für eine Figur je Name. Hier bleibt die Planung der festen und der langsam veränderlichen Ebene.
- Die Altersvorgabe für alle Genres betrifft den Story-Prompt und steht jetzt in `TASK-080`. Das Alter als festes Feld bleibt hier.

### Decided

- Drei Ebenen: fest, langsam veränderlich, momentan (Owner, 2026-12-24).
- Eigenschaften in Worten, keine Zahlen (Owner, 2026-12-24).

### Open

- Felder der festen Ebene; Auslöser und Bestätigung der langsamen Veränderung.

## 2026-12-25 — Steckbrief und Entwicklung in Tasks überführt

### Discussed

- Fester Steckbrief: `NEW-steckbrief-felder` und `NEW-steckbrief-spielstart`. Langsame Veränderung: `NEW-figuren-entwicklung`. Alle unter `NEW-stabile-welt`; die Überlegungen vom 2026-12-24 hier sind die Vorarbeit dazu.
- Bei der Planung mitzunehmen: Zusatzfelder je Genre erst nach dem Kern; Verhältnis zu anderen Figuren gehört in Beziehungen; Alter als Pflichtangabe ist ein Vorschlag, noch keine Entscheidung (siehe auch `TASK-080`).

### Decided

- Die Tasks sind angelegt (Owner, 2026-12-25).

### Open

- Die offenen Punkte im Kopf werden bei der Planung dieser Tasks geklärt.
