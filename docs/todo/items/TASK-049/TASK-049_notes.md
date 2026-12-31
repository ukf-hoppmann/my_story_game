# TASK-049 — Wissen und Sichtbarkeit im Backend befüllen

## State

- Goal/Status: Umgesetzt und in `main` (Backend 0.14.2), aber im Testspiel mit Gemini gingen 6 von 7 Wissenseinträgen der Züge verloren; Nacharbeit nötig. (2026-12-31)
- Next step: Owner entscheidet über die Nacharbeit (Prompt schärfen, eindeutige Namen auflösen). (2026-12-31)
- Open:
  - Nacharbeit A und B, siehe letzter Eintrag; B ändert `llm-integration` §6 (2026-12-31)
  - Geheime Fakten und Sichtbarkeit sind mit einem echten Modell noch nicht vorgekommen (2026-12-31)
  - Von den drei Spielstarten aus `TASK-138` ist einer geprüft (2026-12-31)
- Decided:
  - Merge nach `main` vor dem Test mit dem echten Modell (Owner, 2026-12-30)
  - Plan, sechs Regeltexte und neues Kriterium 2 freigegeben; Umsetzung in neuer Session mit Sonnet (Owner, 2026-12-30)
  - Das Modell nennt „geheim“ und die Wissenden, die Anwendung berechnet die Stufe (Owner, 2026-12-30)
  - Die Wissenden stehen im Story-Prompt an der Faktenzeile (Owner, 2026-12-30)
  - Hängt von `TASK-138` ab: erst eine gemeinsame Extraktion, dann Wissen darin (Owner, 2026-12-30)
  - Das Vergessen (früher Kriterium 2) liegt allein in `TASK-096` (Owner, 2026-12-26)
  - Die Welt-Ansicht im Frontend wird trotzdem vollständig gebaut; Wissensteile zeigen bis dahin einen Leer-Hinweis. (2026-10-14)
  - Sichtbarkeit wird in der UI nur angezeigt, nicht gefiltert; ein Spieler-/Spielleitungsmodus ist eine spätere Entscheidung. (2026-10-14)
- References: Spec TASK-049_spec.md; TASK-138, STORY-022, TASK-018, TASK-079, TASK-080, TASK-096, TASK-103, TASK-104

State confirmed after entry 2026-12-31 — Testspiel: Wissen geht meist verloren (3a0d2e8571f5)

## 2026-10-14 — Befund bei der Welt-Ansicht (Frontend)

### Discussed

- Domäne, Persistenz und API kennen KnowledgeEntry (learned_at/forgotten_at) und Visibility (inkl. actor_known mit actor_id).
- GrantKnowledge wird nirgends erzeugt; eine Vergessen-Operation existiert nicht; initial_world_extraction.py und approve_story_turn_changes.py legen Fakten ohne Sichtbarkeit an (Default public).

### Decided

- Die Welt-Ansicht im Frontend wird trotzdem vollständig gebaut; Wissensteile zeigen bis dahin einen Leer-Hinweis.
- Sichtbarkeit wird in der UI nur angezeigt, nicht gefiltert. Ein Spieler-/Spielleitungsmodus ist eine spätere Entscheidung.

### Open

- Wie die Extraktion Wissen, Vergessen und Sichtbarkeit zuverlässig ableitet (Prompt/Schema), ist zu klären.
- Bezug zu TASK-018 (verdecktes Wissen im Story-Prompt).

## 2026-12-21 — Bezug zur Story STORY-022

### Discussed

- Für das Vergessen und Verlieren von Fakten, Wissen und Gegenständen legt der Owner die Story `STORY-022` unter `EPIC-002` an. Kriterium 2 dieses Tasks (Domänenoperation zum Vergessen, die `forgotten_at` setzt, und Vorschlag durch die Extraktion) überschneidet sich damit.

### Decided

- Kriterien und Ziel dieses Tasks bleiben bis zur Planung unverändert (2026-12-21).

### Open

- Ob Kriterium 2 in `STORY-022` verschoben wird oder hier bleibt; im Rahmen der Planung zu entscheiden.

## 2026-12-26 — Backlog bereinigt

### Discussed

- Open from 2026-12-21 (Kriterium 2 hier oder in `STORY-022`) resolved: Das Vergessen stand doppelt, hier und in `TASK-096`. Es bleibt in `TASK-096`, das auf diesem Task aufbaut. Ziel, Kriterien und Zusammenfassung sind angepasst.
- Open from 2026-10-14 (Bezug zu `TASK-018`) resolved: `TASK-018` ist abgelehnt; wie Verborgenes im Story-Prompt erscheint, regelt `TASK-080` (Kriterium 3). Das wirkt erst, wenn dieser Task die Sichtbarkeit befüllt.
- Beim Abgleich aufgefallen: `llm-integration` §6a schreibt für die Initial-Extraktion leeres Wissen und die Standard-Sichtbarkeit vor. Das widerspricht Kriterium 1 und 2.

### Decided

- Vergessen hier streichen (Owner).

### Open

- Der Regelkonflikt, siehe Kopf.

## 2026-12-30 — Spielstart und Zug zusammenführen

### Discussed

- Der Regelkonflikt mit §6a betrifft nur den Spielstart. Wege: (A) Wissen erst ab dem ersten Zug erfassen, §6a bleibt; (B) schon ab der Eröffnung, §6a ändern. Zuerst A empfohlen, dann B: Modell und Freigabe sind dieselben, und Geheimnisse der Eröffnung gälten bei A als öffentlich.
- Der Owner möchte, dass der Start wie ein Zug läuft. Dann muss Wissen nur einmal gebaut werden und wirkt an beiden Stellen, was B entspricht.

### Decided

- Abhängigkeit von `TASK-138` (Owner). Ziel und Kriterien bleiben.

### Open

- Der Text für §6a zu Wissen und Sichtbarkeit; er wird hier vorgelegt, nicht im anderen Task.
- Mit welcher Zugnummer Wissen aus der Eröffnung gilt.

## 2026-12-30 — Planung

### Discussed

- Wie Sichtbarkeit bestimmt wird: (a) das Modell wählt eine der vier Stufen samt Figur, (b) es sagt nur „geheim“ und wer es weiß, die Anwendung rechnet. (a) entspricht dem Wortlaut von Kriterium 2, ist aber fehleranfälliger, kann den Wissenseinträgen widersprechen und kennt am Start die Spielerfigur noch nicht. Empfehlung: (b).
- Wissen nur für neue Fakten oder auch für vorhandene: Ohne „vorhandener Fakt wird weitererzählt“ legte das Modell ihn doppelt an oder das Wissen ginge verloren. Empfehlung: beides.
- Zugnummer für die Eröffnung: 1 oder 0. 0 bräuchte Änderungen an Domäne, Datenbank und Welt-Ansicht. Empfehlung: 1; Wissen aus Eröffnung und Zug 1 ist dann nicht unterscheidbar.
- Codebefund: Die Bestätigung im Wizard baut die Welt ohne Wissen neu auf; es ginge dort verloren.
- Codebefund: Der Story-Prompt hat Wissenszeilen ohne Inhalt, die bisher nie erschienen. Empfehlung: die Wissenden hier an die Faktenzeile schreiben; der Umgang mit Geheimem bleibt in `TASK-080`.

### Decided

- Nichts.

### Open

- Freigabe des Plans, der Regeltexte und der Anpassung von Kriterium 2 (Owner).

## 2026-12-30 — Freigabe

### Discussed

- Open from 2026-12-30 (Freigabe des Plans, der Regeltexte und der Anpassung von Kriterium 2) resolved: Der Owner hat den Plan noch einmal gelesen und alles freigegeben.
- Empfehlung war, vorher die drei Spielstarts aus `TASK-138` zu machen; der Owner lässt gleich umsetzen.

### Decided

- Umsetzung wie in der Spec, in neuer Session mit Sonnet (Owner).

### Open

- Die drei Spielstarts mit dem echten Modell, siehe `TASK-138`.

## 2026-12-30 — Beginn der Umsetzung

### Discussed

- Abschnitte: Domäne und Stufenregel; Freigabe; Schema, Adapter und Prompts; Anschluss an Start, Bestätigung und Story-Prompt; Regeltexte und Dokumentation.

### Decided

- Umsetzung auf `claude/task-049-wissen-sichtbarkeit`, ohne Merge und Release (Owner).

### Open

- Die drei Spielstarts mit dem echten Modell, siehe `TASK-138`.

## 2026-12-30 — Umsetzung abgeschlossen

### Discussed

- Auf `claude/task-049-wissen-sichtbarkeit` umgesetzt. Grün: Backend-Tests mit PostgreSQL 16 (10 Live-Tests gegen LM Studio nicht ausgeführt), Architekturtests, Tool-Tests, mypy. Durchgehender Ablauf in `Backend/tests/api/test_knowledge_walkthrough.py`. Frontend-Prüfungen nicht ausgeführt (nur zwei Kommentare geändert).
- Kriterien: 1. und 2. umgesetzt, 3. durch Tests gedeckt.

### Decided

- Ein schon bekanntes Wissen wird als verworfen mit Ursache `duplicate` gemeldet; der alte Eintrag bleibt.
- Die Faktenzeile im Story-Prompt nennt nur Wissende, die zum ausgewählten Kontext gehören (wie bei den Besitzern von Zielen).
- Deutscher Aufgabentext des Vergleichstools (`tools/extraction_bench/prompts/v1.md`) und die englische Übersetzung des Fakten-Teils sind mitgezogen; das Tool zählt den neuen Bereich `knowledge` nicht.

### Open

- Probe mit dem echten Modell, ob es „geheim“ und die Wissenden sinnvoll setzt, zusammen mit den drei Spielstarts aus `TASK-138`.
- Wurde ein Extraktions-Prompt in der Oberfläche selbst geändert, behält er den alten Text und fragt nicht nach Wissen, bis er zurückgesetzt wird.

## 2026-12-30 — Prüfung und Merge

### Discussed

- Ergebnis in der Planungs-Session geprüft: Code, Regeltexte und Tests passen zur Spec.
- Erst mergen und dann testen spart doppelte Spielstarte; dafür ist bei einem Fehler schwerer zu sehen, ob er von `TASK-138` oder von hier kommt. Empfehlung: erst mergen.

### Decided

- Merge nach `main` (Owner).

### Open

- Siehe Kopf.

## 2026-12-31 — Testspiel: Wissen geht meist verloren

### Discussed

Grundlage: Export vom 2026-12-31, 10 Züge, Logmodus `debug`, alle Aufgaben mit `gemini-3.5-flash-lite`.

- In den Zügen schlug das Modell 7 Wissenseinträge vor, 6 davon verwarf die Freigabe als unbekannten Verweis. Gespeichert wurden nur einer aus dem Spielstart und einer aus Zug 10.
- Ursache: Das Modell nannte die Figur mit ihrem Namen statt mit dem Handle. Die Freigabe nimmt bei Vorhandenem nur Handles an; ein Name wird nur bei Einträgen aufgelöst, die im selben Vorschlag neu sind (`merge_extraction_parts.py`). Beim Spielstart ist alles neu, deshalb klappte es dort.
- Der Prompt verlangt für Vorhandenes das Handle, sagt bei `known_by` aber nur „Trag die Figuren ein“.
- Folge: Im Story-Prompt fehlt bei den meisten Fakten, dass die Spielerfigur sie kennt.
- Geheime Fakten kamen nicht vor, alle Fakten sind öffentlich. Die Sichtbarkeit ist damit nicht geprüft.

| Weg | Für | Gegen |
|---|---|---|
| A: Prompt: in `known_by`, `learned_by` und `forgotten_by` ausdrücklich das Handle aus dem Register verlangen | klein, keine Regeländerung | hängt weiter am Modell |
| B: Namen auflösen, wenn genau ein vorhandener Eintrag so heißt | wirkt bei jedem Modell, wie heute schon bei neuen Einträgen | Änderung von `llm-integration` §6 |

Empfehlung: A und B. Bei mehreren Treffern fällt der Eintrag wie heute weg.

### Decided

- Noch nichts. Status zurück auf „In progress“, weil mit dem echten Modell kaum Wissen ankommt.

### Open

- Weg A und B freigeben.
- Ein Spiel mit einem Geheimnis.
