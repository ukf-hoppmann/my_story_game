# TASK-096 — Unwichtig Gewordenes aufräumen

## State

- Goal/Status: Unwichtig Gewordenes regelmäßig aufräumen, Verbrauchtes bleibt weg; umgesetzt, geprüft und in `main` (Backend 0.15.4); wartet auf Bestätigung. (2026-12-31)
- Next step: Owner spielt ein neues, längeres Spiel mit dem echten Modell, sieht den Verlauf der Welt-Ansicht an und bestätigt die Task. (2026-12-31)
- Open:
  - Wie gut das echte Modell urteilt, zeigt erst ein längeres Spiel (2026-12-30)
- Decided:
  - Verbrauchtes oder Zerstörtes bleibt weg; neuer Regeltext freigegeben (Owner, 2026-12-31)
  - Merge nach `main` vor dem Test mit dem echten Modell (Owner, 2026-12-30)
  - Plan, neue Beschreibung und vier Regeltexte freigegeben; Umsetzung in neuer Session mit Sonnet (Owner, 2026-12-30)
  - Speichern, seit welchem Zug etwas dabei ist; Schonfrist statt „die neuesten 10 bleiben“ (Owner, 2026-12-30)
  - Gerade Benutztes darf durch die übrigen Regeln trotzdem weggehen, wie ein liegen gelassener Gegenstand (Owner, 2026-12-30)
  - Aufräumen durch das Modell im Takt der Zusammenfassung, mit festen Schutzregeln (Owner, 2026-12-30)
  - Vergessen durch die Handlung wird ein eigener, späterer Task (Owner, 2026-12-30)
  - Gemeint ist: Fakten, Geheimnisse, Wissen und Gegenstände sollen wieder weggehen, damit sich nicht alles ansammelt (Owner, 2026-12-30)
  - Das Vergessen liegt vollständig hier, `TASK-049` legt Wissen nur an (Owner, 2026-12-26)
- References: Spec TASK-096_spec.md; TASK-142, TASK-049, TASK-080, STORY-022

State confirmed after entry 2026-12-31 — Testspiel: Aufräumen lief einmal (57d05e1def85)

## 2026-12-30 — Planung

### Discussed

- Codebefund: `forgotten_at` gibt es in Domäne, Datenbank, API und Welt-Ansicht, nichts setzt es. `active_knowledge` beachtet es nicht; `DeriveFactVisibility` bekommt schon nur, wer den Fakt noch kennt. Je Figur und Fakt ist ein Eintrag erlaubt (Domäne und Primärschlüssel).
- Wann gilt etwas als vergessen? Möglich: nach einer Zahl von Zügen oder nur, wenn die Erzählung es zeigt. Empfehlung: nur die Erzählung. Von selbst zu vergessen würde Figuren Wichtiges nehmen; gegen zu viele Fakten hilft schon die Auswahl.
- Erneutes Lernen: (a) derselbe Eintrag gilt ab dem neuen Zug wieder; keine Migration, aber die frühere Zeitspanne fehlt in der Welt-Ansicht. (b) mehrere Einträge je Figur und Fakt; volle Geschichte, braucht aber Migration und Änderungen an der Oberfläche. Empfehlung: (a), der Fall ist selten.
- Sichtbarkeit eines Geheimnisses: neu berechnen oder stehen lassen. Neu berechnen folgt der Regel aus `TASK-049` (abgeleitet aus denen, die es wissen); dafür kann ein Geheimnis, das der Spieler schon gelesen hat, wieder als `director_only` gelten. Empfehlung: neu berechnen, die Oberfläche filtert nicht danach.
- Wissende im Weltausschnitt der Extraktion: Ohne sie müsste das Modell raten, wer etwas vergessen kann. Kosten: etwas längerer Prompt. Empfehlung: zeigen.

### Open

- Siehe Kopf.

## 2026-12-30 — Gemeint ist Aufräumen, nicht ein Vergessenszauber

### Discussed

- Owner: Fakten sollen nicht dauerhaft gespeichert bleiben, auch Geheimnisse, Wissen und Gegenstände müssen irgendwann wieder weggehen; sonst sammelt sich alles an. Der bisherige Aufbau taugt zusätzlich für Vergessen durch einen Zauber.
- Codebefund: Weg gehen heute momentane Fakten (nie gespeichert), Szenen-Fakten und herrenlose Gegenstände beim Szenenwechsel, Verbrauchtes und Widerlegtes. Dauerhafte Fakten bleiben, bis die Erzählung sie widerlegt; Gegenstände im Besitz bleiben ebenso. Wissen verschwindet mit seinem Fakt aus den Prompts (`active_knowledge`).
- Folge: `ApplySelectionBudget` behält bei mehr als 20 passenden Fakten die ersten der Liste, also die ältesten. Neue Fakten fallen dann aus dem Story-Prompt.
- Möglichkeiten: (a) feste Frist nach Zügen; einfach und ohne Modell, trifft aber auch Wichtiges wie ein lange ruhendes Geheimnis. (b) Das Modell prüft im Takt der Zusammenfassung die älteren Einträge und nennt, was erledigt oder bedeutungslos ist; trifft gezielter, kostet alle x Züge einen Aufruf und kann sich irren. (c) alte Fakten verdichten; verliert Einzelheiten und ist aufwendig. Empfehlung: (b) mit festen Schutzregeln (Neues bleibt, begrenzte Zahl je Durchgang, nichts wird gelöscht, nur als nicht mehr aktiv markiert).
- (b) ist das am 2026-12-21 zurückgestellte „Ausmisten per Modellaufruf“ (`STORY-022`).

### Open

- Siehe Kopf.

## 2026-12-30 — Aufräumen geplant

### Discussed

- Schutz für Neues: (a) Zug der Entstehung speichern; genau, braucht aber eine Migration für Fakten und Gegenstände. (b) Die neuesten 10 Fakten und 5 Gegenstände der gespeicherten Reihenfolge schützen; keine Migration, kleine Welten kosten keinen Aufruf. Empfehlung: (b). Das ersetzt „bleibt mindestens einige Züge“ aus dem Vorschlag an den Owner.
- Takt: eigener Takt oder der der Zusammenfassung. Empfehlung: der vorhandene, dann stehen auch die passenden Erzähltexte fest.
- Zweiter Versuch bei Fehler wie bei der Hauptquest? Nein, der nächste Durchgang prüft dieselben Einträge.
- Rückkehr: Entfernte Gegenstände im Besitz kämen sonst als neue ohne ihre Geschichte wieder; deshalb zählt künftig auch der Besitzer in der Szene.
- Titel, Ziel und Kriterien beschreiben noch das Vergessen durch die Handlung; der neue Text steht in der Spec und wird erst nach Freigabe eingetragen.

### Decided

- Richtung „Aufräumen durch das Modell“, Vergessen durch die Handlung ausgegliedert (Owner).

### Open

- Siehe Kopf.

## 2026-12-30 — Schonfrist statt fester Zahl

### Discussed

- Einwand des Owners: Bleiben immer die 10 neuesten Fakten, sind sie dauerhaft aktiv, sobald wenig Neues entsteht. Gerade wenn die Extraktion gut arbeitet, würde also nie aufgeräumt. Besser ist es, den Zug der Entstehung zu speichern und jedem Eintrag eine Schonfrist zu geben.
- Kosten: eine kleine Migration (zwei leere Spalten wie bei `inactive_at`). Alte Einträge ohne Zugnummer gelten als alt.
- Vorschlag für die Dauer: Fakten 10 Züge, Gegenstände 5.

### Decided

- Variante (a) aus dem Eintrag „Aufräumen geplant“ statt (b) (Owner).
- Der Schutz für gerade Benutztes gilt nur für das Aufräumen, die übrigen Regeln gehen vor (Owner).

### Open

- Siehe Kopf.

## 2026-12-30 — Freigabe

### Decided

- Plan mit Schonfrist (Fakten 10, Gegenstände 5 Züge), Titel, Ziel, Kriterien, Kriterium 5 von `STORY-022` und die vier Regeltexte freigegeben (Owner). Titel, Ziel und Kriterien sind eingetragen.
- Umsetzung in neuer Session mit Sonnet, ohne Merge nach `main` (Owner).

### Open

- Siehe Kopf.

## 2026-12-30 — Umsetzung

### Discussed

- Umgesetzt wie in der Spec, in fünf Abschnitten auf `claude/task-096-aufraeumen`. Die vier Regeltexte stehen wortgetreu in den Architektur-Dateien.
- Geprüft: alle Backend-Tests mit PostgreSQL (3614 bestanden, 10 Live-Tests mit LM Studio übersprungen), Architekturtests, mypy, Tool-Tests (225). Durchlauf über die echte Anwendung mit nachgebildetem Modell (`Backend/tests/api/test_tidying_walkthrough.py`): aufräumen in Zug 12, neu laden, Prompt ohne das Entfernte, zurückspulen. Nicht geprüft: echtes Modell, Oberfläche im Browser (Frontend unverändert).
- Ergänzungen über die Spec hinaus, jeweils klein:
  - Ein Prompt-Satz (Datei) ohne die neue Aufgabe `world_tidy` lädt trotzdem und nimmt sie aus dem `default`; sonst würde ein früher geschriebener Satz den Start verhindern. Die Standarddatei braucht sie weiterhin. Ausgeliefert wird derzeit kein Satz.
  - „Besitzer in der Szene“ gilt auch, wenn der Besitzer erst in diesem Zug dort ankommt.
  - Schutz „wird gerade benutzt“: es zählt auch ein Eintrag, den die Extraktion nur nennt, selbst wenn ihr Vorschlag verworfen wird.
- Folge der freigegebenen Rückkehr-Regel: Auch ein verbrauchter Gegenstand, der noch seinem Besitzer zugeordnet ist, kommt zurück, wenn ein gleichnamiger auftaucht und der Besitzer in der Szene ist (zum Beispiel ein neuer „Trank“).
- Zählung: Eröffnung und erster gespielter Zug tragen beide die Nummer 1 (wie schon beim Wissen).

### Open

- Siehe Kopf.

## 2026-12-30 — Prüfung und Merge

### Discussed

- Ergebnis in der Planungs-Session geprüft, zusammengeführt mit dem neuesten `main`: Code, Regeltexte und Tests passen zur Spec.
- Vermuteter Fehler (Kennung statt Name bei Fakten über einen entfernten Gegenstand) bestätigte sich nicht: `active_facts` lässt solche Fakten weg. Keine Änderung.
- Rückkehr eines verbrauchten Gegenstands beim selben Besitzer: dem Owner vor dem Merge genannt; ein alter Zustand kann noch daran hängen.

### Decided

- Merge nach `main` (Owner).

### Open

- Siehe Kopf.

## 2026-12-31 — Verbrauchtes bleibt weg

### Discussed

- Die Anwendung speichert heute nicht, warum ein Gegenstand nicht mehr aktiv ist (verbraucht, liegen gelassen, aufgeräumt).
- Vorschlag: eine leere Spalte mit dem Grund. Über den Besitzer kommt nur Aufgeräumtes zurück, über den Ort alles außer Verbrauchtem. Einträge ohne Grund (laufende Spiele) verhalten sich wie vor diesem Task.
- Verworfen: die Rückkehr über den Besitzer streichen (Aufgeräumtes käme dann ohne seine Geschichte neu); beim Verbrauchen den Besitz löschen (der Verlauf verliert, wem es gehörte).
- Vorgeschlagener Regeltext statt des bisherigen Satzes: „A later new item that carries the name of an inactive item is not created when the place of that item is in the scene before or after the turn, or, for a tidied item, its owner is: the inactive item becomes active again. An item the narration used up or destroyed never comes back. Every inactive item stores why it left.“

### Decided

- Verbrauchtes bleibt weg (Owner).

### Open

- Siehe Kopf.

## 2026-12-31 — Verbrauchtes bleibt weg, umgesetzt

### Discussed

- Regeltext freigegeben und wortgetreu eingetragen; Grund in neuer Spalte `inactive_reason` (Migration 032).
- Zwei ältere Tests erwarten beim Verbrauchen jetzt den Grund.

### Decided

- Neuer Regeltext freigegeben (Owner).

### Open

- Siehe Kopf.

## 2026-12-31 — Nacharbeit geprüft und gemergt

### Discussed

- Prüfung in der Planungs-Session, zusammengeführt mit dem neuesten `main`: Code, Regeltext und Tests passen, keine Befunde.

### Decided

- Nach `main` gemergt (Owner), Merge 0e76d53, Release Backend 0.15.4.

### Open

- Siehe Kopf.

## 2026-12-31 — Testspiel: Aufräumen lief einmal

### Discussed

Grundlage: Export vom 2026-12-31, 10 Züge, Logmodus `debug`, alle Aufgaben mit `gemini-3.5-flash-lite`.

- Der Aufruf lief einmal, in Zug 10, und kostete den Zug nichts. Vorgelegt wurden 3 Gegenstände und wegen der Schonfrist keine Fakten; das Modell nannte nichts. Das ist richtig, alle drei gehören zum Schauplatz.
- Ob das Modell gut urteilt, zeigt das Spiel nicht, dafür war es zu kurz. Zwei überholte Fakten waren noch in der Schonfrist (`TASK-104`); ein längeres Spiel würde zeigen, ob sie dann gehen.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.
