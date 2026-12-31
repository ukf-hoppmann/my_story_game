# STORY-022 — Vergessen und Verlieren: Wissen, Fakten und Gegenstände

## State

- Goal/Status: Alle erforderlichen Tasks sind umgesetzt; `TASK-096` und `TASK-142` (nicht erforderlich) sind in `main` und warten auf Bestätigung, `TASK-103` (nicht erforderlich) wartet auf die Messung. (2026-12-31)
- Next step: Owner spielt ein längeres Testspiel; danach Kriterien der Story prüfen und über `TASK-103` entscheiden. (2026-12-31)
- Open:
  - Ob später (d) alte Fakten verdichten ergänzt wird (2026-12-20)
- Decided:
  - `TASK-096` ist das regelmäßige Aufräumen per Modellaufruf; Vergessen durch die Handlung ist `TASK-142` (Owner, 2026-12-30)
  - Das Vergessen liegt allein in `TASK-096`, nicht mehr in `TASK-049` (Owner, 2026-12-26)
  - `TASK-092` abgeschlossen (Owner, 2026-12-26)
  - Gegenstände: vorerst genügt die Besitzbeziehung; weitere Regeln können später kommen und dürfen nicht verbaut werden (Owner, 2026-12-20)
  - Gegenstände werden als Mischung aus (b) und (c) behandelt (Owner, 2026-12-21)
  - Weitergegeben oder abgelegt = (b); verbraucht oder zerstört = (c) (Owner, 2026-12-21)
  - (c) markiert „nicht mehr vorhanden“: bleibt Historie, verschwindet aus allen Prompt-Eingaben (Owner, 2026-12-21)
  - Irrelevante Fakten sollen schnell vergessen oder besser gar nicht aufgenommen werden (Owner, 2026-12-21)
  - Die Story liegt unter `EPIC-002`, optional für das Epic (Owner, 2026-12-21)
  - Definition: Ein Fakt gilt über die aktuelle Szene hinaus und kann spätere Handlung beeinflussen; Handlungen, Gesprochenes, Stimmungen und momentane Lage sind keine Fakten (Owner, 2026-12-21)
  - Fünf Tasks: Prompt schärfen, Status „nicht mehr aktiv“, Verlust vorschlagen, Lebensdauer Szene, Wissen vergessen (Owner, 2026-12-21)
  - `TASK-103` gehört zu dieser Story; Beschreibung schützen und Prüfregeln liegen unter `STORY-024` (Owner, 2026-12-25)
- References: TASK-083, STORY-024, TASK-079, TASK-049, TASK-018, TASK-080, TASK-090, TASK-025, TASK-028

State confirmed after entry 2026-12-31 — Freiwillige Tasks geplant (a549bcad65ce)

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

## 2026-12-21 — Planungsstart: Codebefund und Fälle

### Discussed

Codebefund:

- Fakten selbst haben keinen Vergessen-Zustand. `forgotten_at` hängt nur am `KnowledgeEntry` (eine Figur weiß einen Fakt). „Vergessen“ betrifft also das Wissen einer Figur; ein Fakt der Welt kann nur unwahr werden (`RemoveFact`) oder bedeutungslos.
- Die Zug-Extraktion kann schon `removed_links` und `removed_facts` vorschlagen. Der Prompt `story.base/1.toml` regelt Ortswechsel und „Tatsache gilt nicht mehr“, aber nicht den Verlust von Besitz (weggeben, ablegen, verbrauchen, zerstören).
- Entitäten werden nie entfernt (kein `RemoveEntity`). Ein verbrauchter oder zerstörter Gegenstand bleibt als Entität ohne Besitzer in der Welt.
- Jede Revision ist ein vollständiger Snapshot, alte Revisionen bleiben erhalten. Auch hart Entferntes bleibt in der Historie nachvollziehbar; die Frage „nachvollziehbar“ ist damit weitgehend beantwortet.
- Story-Prompt und Extraktion bekommen denselben budgetierten Ausschnitt (15 Entitäten, 20 Fakten, 10 Ziele). Über dem Budget wird in Listenreihenfolge gekappt (Befund aus `TASK-080`). Mehr Altlast heißt also: Relevantes kann aus dem Ausschnitt fallen, und die Welt-Ansicht wird voll.
- Wissenseinträge werden heute gar nicht angelegt (`TASK-049`); Wissen vergessen setzt voraus, dass es erst entsteht.

Vorgeschlagene Fälle:

1. Gegenstand wechselt den Besitz oder wird abgelegt: Besitzbeziehung entfernen, Gegenstand bleibt in der Welt (neuer Besitzer oder `located_in` an einem Ort). Entspricht (b). Technisch vorhanden, fehlt nur im Prompt.
2. Gegenstand hört auf zu existieren (verbraucht, zerstört): Entität verlässt den aktuellen Zustand, bleibt in der Historie. Entspricht (c). Braucht eine neue Domänenoperation.
3. Fakt wird unwahr: `RemoveFact`, vorhanden.
4. Fakt ist noch wahr, aber nicht mehr relevant: heute kein Mittel außer dem Budget (a).
5. Figur vergisst Wissen: `forgotten_at`, setzt `TASK-049` voraus.

Vorgeschlagene Reihenfolge: zuerst Gegenstände (Fälle 1 und 2) und die Prompt-Regel dazu, weil das ohne `TASK-049` geht und die Ansammlung direkt verringert; danach Fall 4; Fall 5 mit oder nach `TASK-049`.

### Open

- Wo stört die Menge am meisten: Welt-Ansicht, Qualität der Erzählung, Extraktion?
- Fall 2: Entität entfernen oder als „nicht mehr vorhanden“ markieren (berührt Regel 10 der Architektur, falls als Archivierung verstanden).
- Fall 4: Gibt es überhaupt ein Mittel jenseits des Budgets (Markierung, Relevanzrang, Verdichten), oder reicht eine bessere Auswahl?
- Ob Vorschlag (b) für Fakten damit hinfällig ist, weil Fakten keinen Vergessen-Zustand haben.

## 2026-12-21 — Antworten des Owners: Fakten füllen sich mit Kurzlebigem

### Discussed

- Beobachtung des Owners (Welt-Ansicht, Figur Lotta, 13 Fakten): „Lotta ist neun Jahre alt“ ist wichtig und soll bleiben. „Lotta stochert mit Holz im Feuer“, „Lotta klagt, dass der Boden kalt ist“, „Lotta sagt vom Kamin her, sie wolle es auch wissen“ und ähnliche sind nach ein bis zwei Zügen bedeutungslos. Die Fakten sind eine Sammlung kurzlebiger Infos, die niemand braucht.
- Der Holzstocher wurde weggelegt (Zustand „Liegt auf dem Kaminstein“, keine Beziehung). Er ist spätestens nach einem Szenenwechsel bedeutungslos.
- Frage des Owners: Ist festgelegt, wofür Fakten da sind? Befund: nein. Domänenmodell: „a confirmed canonical statement about the story world“. Der Extraktions-Prompt verlangt nur in der Erzählung beobachtbare Änderungen mit wörtlichem Beleg; das lädt dazu ein, Handlungen und Aussagen als Fakten abzulegen. Dafür gibt es aber schon die letzten Züge und die Zusammenfassung im Story-Prompt.

### Decided

- Mengenproblem: Das Weltwissen füllt sich zu stark; Ziel ist, irrelevante Fakten schnell zu vergessen oder besser gar nicht erst aufzunehmen (Owner, 2026-12-21).
- Gegenstände: weitergegeben oder abgelegt ist (b), verbraucht oder zerstört ist (c) (Owner, 2026-12-21).
- Fall (c): Der Gegenstand wird als „nicht mehr vorhanden“ markiert, bleibt als Historie erhalten und verschwindet aus allen Eingaben für Prompts (Story, Extraktion usw.). Er dient nur noch dem Nachvollziehen (Owner, 2026-12-21, wichtig).
- Wie Fakten gar nicht erst aufgenommen oder schnell vergessen werden, ist die Kernfrage der Planung (Owner, 2026-12-21).

### Open

- Zweck von Fakten festlegen und Kriterien, was aufgenommen wird.
- Mechanismus für das Vergessen kurzlebiger Fakten (Lebensdauer, Szenenwechsel, Prüfung durch das Modell).

## 2026-12-21 — Definition von Fakten und Aufteilung in fünf Tasks

### Discussed

- Definition: Ein Fakt ist eine Wahrheit über die Welt, die über die aktuelle Szene hinaus gilt und spätere Handlung beeinflussen kann (z. B. „Lotta ist neun“, „Die Brücke ist eingestürzt“). Keine Fakten: Handlungen, Gesprochenes, Stimmungen, momentane Lage (gehört in Beziehungen oder Zustände). Was gerade geschah, steht schon in den letzten Zügen und der Zusammenfassung.
- Hebel: (1) gar nicht erst aufnehmen (Prompt), (2) Lebensdauer dauerhaft/Szene mit Ablauf beim Szenenwechsel, (3) nachträgliches Ausmisten per Modellaufruf. (3) wird zurückgestellt, bis (1) und (2) gemessen sind.
- Gemeinsamer Unterbau: Status „nicht mehr aktiv“ mit Zugnummer für Fakten und Entitäten; nicht aktive Einträge fallen aus allen Prompt-Eingaben, bleiben als Historie und erscheinen abgesetzt in der Welt-Ansicht.
- Architekturregel 10 (Lebenszyklus `active → archived → purged`) ist für entfernbare Anwendungsdaten geschrieben; ob und wie sie für Weltdaten gilt, wird im Task zum Unterbau geklärt.

### Decided

- Die Definition von Fakten gilt (Owner, 2026-12-21).
- Fünf Tasks in dieser Reihenfolge: `TASK-092` (Prompt schärfen, mit dem Vergleichs-Tool gemessen), `TASK-093` (Unterbau), `TASK-094` (Gegenstände, nach dem Unterbau), `TASK-095` (nach dem Unterbau), `TASK-096` (nach `TASK-049`) (Owner, 2026-12-21).
- Nachträgliches Ausmisten per Modellaufruf ist zurückgestellt.

### Open

- Ob Ziel und Kriterien der Story an die Aufteilung angepasst werden (z. B. Kriterium „irrelevante Fakten werden nicht aufgenommen“).

## 2026-12-21 — Ziel und Kriterien an die Aufteilung angepasst

### Discussed

- Nach dem Sync tragen die Tasks die Nummern `TASK-092` bis `TASK-096`. Ziel und Kriterien der Story folgten noch dem ersten Entwurf (Vergessen als Markierung, Besitz beenden oder entfernen).

### Decided

- Ziel und Kriterien neu gefasst nach der Aufteilung: Zweck von Fakten, Status „nicht mehr aktiv“, Verlust von Gegenständen, Ablauf von Szenen-Fakten, Vergessen von Wissen, Erweiterbarkeit, Tests und Techdocs. Jedes Kriterium nennt seinen Task (Owner, 2026-12-21).

### Open

- Siehe Kopf.

## 2026-12-24 — Paket 2 aus TASK-083 übernommen

### Discussed

- Die Auswertung eines ganzen Spiels (`TASK-083`, 2026-12-24) zeigt: Der geschärfte Prompt allein hält Unnötiges mit dem kleinen Extraktionsmodell nicht ab. 15 von 29 neuen Fakten waren Momentaufnahmen.
- Zuordnung der Vorschläge: M5 = `TASK-101`, M6 = `TASK-095` (dort um „momentan“ erweitert, weil die Lebensdauer schon Teil der Aufgabe war), M7 = `TASK-102`, M8 = `TASK-103`.
- Was hineinkommt, war 2026-12-21 noch ausgeklammert und als Wunsch in `TASK-079` notiert. Mit den neuen Tasks gehört es zu dieser Story. Ziel unverändert, Kriterien 8 und 9 ergänzt.
- Grenze von M8: In Beziehungen und Szene darf auch ein neuer Name stehen. Eine reine Auswahlliste passt dort nicht; sicher verhindert sie nur unbekannte Verweise beim Entfernen und Aktualisieren (im Beispiel 4 von 20 verworfenen Einträgen).

### Decided

- Der Owner hat die Tasks beauftragt (2026-12-24).

### Open

- Die Prüfregeln und das Verwerfen von Momentanem ändern `story-turn` Regel 4 („Everything else is approved“). Der Text wird vor der Umsetzung vorgelegt; freigegeben ist bisher nur die Namensregel.

## 2026-12-25 — Zwei Tasks an STORY-024 abgegeben

### Discussed

- Der Owner will die Reihenfolge für die stabile Welt in einer Story haben. `TASK-101` und `TASK-102` ziehen deshalb um, die am 2026-12-24 ergänzten Kriterien 8 und 9 entfallen hier wieder.

### Decided

- Umzug der beiden Tasks (Owner, 2026-12-25).

### Open

- Siehe Kopf.

## 2026-12-25 — `TASK-095` vor dem Testspiel

### Discussed

- Die Reihenfolge gegenüber `STORY-024`; Gründe stehen in den Notizen von `TASK-095`.

### Decided

- `TASK-095` wird vor dem Testspiel umgesetzt (Owner, 2026-12-25).

### Open

- Siehe Kopf.

## 2026-12-26 — Backlog bereinigt

### Discussed

- Open from 2026-12-21 (Verhältnis zu `TASK-049`) resolved: Kriterium 2 dort ist gestrichen. `TASK-049` legt Wissen an, `TASK-096` lässt es vergessen.
- `TASK-092` ist ohne Vorher/Nachher-Messung abgeschlossen; Gründe in dessen Notizen.

### Decided

- Beides vom Owner bestätigt.

### Open

- Siehe Kopf.

## 2026-12-30 — Vergessen heißt Aufräumen

### Decided

- Das am 2026-12-21 zurückgestellte Ausmisten per Modellaufruf wird umgesetzt, als `TASK-096`; Kriterium 5 ist angepasst (Owner). Gründe in den Notizen von `TASK-096`.

### Open

- Siehe Kopf.

## 2026-12-31 — Freiwillige Tasks geplant

### Discussed

- `TASK-142` ist baureif geplant. `TASK-103` hat einen Plan mit vorgeschalteter Messung, weil sein Nutzen offen ist. Gründe stehen in den Notizen der Tasks.

### Open

- Siehe Kopf.
