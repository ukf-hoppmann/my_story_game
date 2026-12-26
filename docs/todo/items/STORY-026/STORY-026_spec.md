# STORY-026 — Spezifikation: Ziele im Spiel (Entwurf)

Entwurf vom 2026-12-27, noch nicht freigegeben. Was mit **Vorschlag** beginnt,
hat der Owner noch nicht entschieden; alles andere ist entschieden oder folgt
daraus. Gründe und verworfene Wege stehen in den Notizen.

## Umfang

- Diese Story bringt die Hauptquest: ableiten, anzeigen, erzählen, beenden.
- Nebenquests sind nur vorbereitet: Das Datenmodell kennt sie, aber nichts legt
  sie an. Sie kommen erst, wenn die Hauptquest stabil läuft.
- Nur Ziele der Spielerfiguren, nie die von NPCs. Der Spieler legt keine an.

## Modell

- `Goal` behält Art (`main`, `side`), Titel, Beschreibung und Status.
- Neuer Status „aufgegeben“ neben offen, erledigt und gescheitert.
- Neu: die Figuren, denen das Ziel gehört (keine, eine oder mehrere, jede eine
  Spielerfigur). Gespeichert wird die Figur, nicht das Konto: Welches Konto sie
  steuert, steht schon in der Mitgliedschaft (`controlled_entity_ids`). Damit
  ist ein Spiel mit mehreren Spielern möglich, ohne Ziele umzubauen.
- Neu: der Zug, in dem das Ziel begann, und der, in dem es endete.
- Höchstens eine offene Hauptquest je Figur.
- Die Verknüpfung mit anderen Einträgen (`related_entity_ids`) steuert nicht
  mehr, ob ein Ziel in den Prompt kommt.

## Spielstart

- Die Eröffnung liefert zusätzlich eine Hauptquest (Titel, Beschreibung),
  abgeleitet aus Prämisse, Genre und Eröffnung. Kein weiterer Modellaufruf.
- Es gibt immer eine, auch bei ruhigen Geschichten; dann ist sie offen
  formuliert, etwa „Gewinne ihr Vertrauen“.
- Gilt im Spieler-Modus und in der Regie gleich. Beim Bestätigen gehört die
  Quest den Figuren, die dort als Spieler markiert sind. Ist in der Regie keine
  markiert, gehört sie niemandem und gilt für die Geschichte.
- Das Bestätigen darf Ziele nicht mehr verwerfen (`_apply_decisions`).
- **Vorschlag:** Mehrere Spielerfiguren teilen sich eine Hauptquest.
- **Vorschlag:** Der letzte Schritt des Wizards zeigt die Quest; Titel und
  Beschreibung sind dort änderbar.

## Im Zug

- Ein eigener Aufruf prüft nach der Erzählung, ob sie die offene Hauptquest
  erledigt oder scheitern lässt. Er bekommt nur die neue Erzählung und die
  Quest, nicht die Eingabe des Spielers und nicht die ganze Welt.
- Ein Ende braucht eine Belegstelle aus der Erzählung. Fehlende Erwähnung
  beendet nichts. Titel und Beschreibung ändert der Aufruf nie.
- Das Ergebnis geht durch die gemeinsame Freigabe und wird mit dem Zug
  gespeichert.
- Scheitert der Aufruf auch beim zweiten Versuch, bleibt der Zug gültig und die
  Quest, wie sie ist.
- Bei ausgeschalteter Weltverfolgung entfällt die Prüfung.
- **Vorschlag:** Endet die Hauptquest, leitet ein weiterer Aufruf mit dem
  Story-Modell die nächste ab, aus Prämisse, Zusammenfassung und letzten Zügen.
  Er läuft nur in diesem Fall.

## Erzählung

- Offene Ziele stehen immer im Erzähl-Prompt, mit den Figuren, denen sie
  gehören. Beendete stehen nicht darin.
- Ein neuer Absatz in allen sechs Prompt-Dateien: Die Quest gibt eine Richtung
  vor, keinen Zwang. Die Spielerfigur verfolgt sie nur auf Eingabe des
  Spielers. Der Text nennt sie nicht wie eine Aufgabenliste.
- Einer der Vorschläge zum Weiterspielen führt zur Hauptquest.

## Oberfläche

- Das Feld neben der Geschichte zeigt die offene Hauptquest.
- „Ziele“ in der Navigation öffnet eine Seite mit offenen und beendeten Zielen,
  je mit Zug von Beginn und Ende.
- Drei Aktionen je Ziel:
  - **Noch mal prüfen** (offen): Die KI prüft die Quest gegen alle Züge seit
    ihrem Beginn, höchstens die letzten 20, und nicht nur gegen den letzten. Die
    Seite zeigt das Ergebnis, auch wenn die Quest offen bleibt.
  - **Aufgeben** (offen).
  - **Wieder öffnen** (beendet), nur solange keine andere Hauptquest derselben
    Figur offen ist.
- Selbst als erledigt markieren kann der Spieler ein Ziel vorerst nicht.
- Jede Aktion erzeugt einen neuen Stand ohne Zug, wie das Ändern einer Figur.
  Während ein Zug läuft, sind sie gesperrt.
- „Ab hier neu erzählen“ setzt auch die Ziele auf den Stand davor.

## Regeländerungen

Der Wortlaut kommt mit dem Umsetzungsplan und braucht die Freigabe des Owners.

- `llm-integration` §5a: Die Eröffnung darf eine Hauptquest liefern.
- `llm-integration` §6b: Das Bestätigen übernimmt sie und trägt die Figuren ein.
- `llm-integration` §6a bleibt: Die erste Extraktion liefert weiter keine Ziele.
- `story-turn` Regel 1: verdeckte Ziele streichen, es gibt sie nicht.
- `story-turn` Regel 2: Offene Ziele sind immer dabei.
- `story-turn` Regel 4: Freigabe für das Ende eines Ziels.
- `story-turn`, neu: Scheitert die Prüfung, bleibt der Zug gültig; eine Prüfung
  außerhalb eines Zugs ist erlaubt.

## Nicht enthalten

- Nebenquests erkennen, Ziele von NPCs, geheime Pläne, Fortschrittsbalken.
- Eine Hauptquest für Spiele, die vor dieser Story begonnen wurden.
- Ein Spiel mit mehreren Spielern.

## Neuer Wortlaut für die Story (Vorschlag)

- Goal: Das Spiel leitet aus der Geschichte eine Hauptquest für die
  Spielerfiguren ab, zeigt sie, berücksichtigt sie beim Erzählen und erkennt,
  wann sie endet. Nebenquests sind vorbereitet.
- Completion criteria:
  1. Mit dem Owner ist entschieden, wie Ziele entstehen, sich ändern und enden.
  2. Der Spielstart legt eine Hauptquest an, und Züge schließen sie ab, geprüft
     und freigegeben wie jede andere Änderung der Welt.
  3. Jedes Ziel speichert, welchen Figuren es gehört.
  4. „Ziele“ in der Navigation und das Feld neben der Geschichte zeigen offene
     und beendete Ziele; der Spieler kann eines erneut prüfen lassen, aufgeben
     und wieder öffnen.
  5. Die Erzählung berücksichtigt die offene Hauptquest.
  6. In einem Testspiel hat der Owner bewertet, ob die Hauptquest passt und
     richtig endet.
  7. Tests und Techdocs sind aktualisiert.
