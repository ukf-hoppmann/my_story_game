# NEW-schauplatzwechsel — Spezifikation: Schauplatzwechsel

Freigegeben durch den Owner am 2026-12-25.

## Regeltext

`story-turn` Regel 4, „Dependents and pairs“, nach dem Satz „The `located_in`
of a character or creature is removed only together with an approved new one.“:

> When the proposal removes it without a resolvable new place, the main scene
> location of the proposal becomes the new one, if that is a different place.

Alle anderen Regeln bleiben unverändert.

## Verhalten

1. **Schauplatz im richtigen Aufruf.** `scene` gehört zum Teil `ENTITIES`
   statt `RELATIONS`. Der Aufruf für Figuren und Orte bekommt dafür auch den
   Abschnitt `[scene]`; der Aufruf für Beziehungen behält ihn als Eingabe,
   weil er für abgelegte Gegenstände den Ort braucht. Bei einem Aufruf ändert
   sich nur der Prompt-Text, bei zweien liegen beide Teile ohnehin zusammen.
2. **Prompt-Texte** (in allen Sets gleich):
   - Figuren und Orte: „Schauplatz (scene): die Orte, an denen die Handlung am
     Ende des Abschnitts ist, wichtigster zuerst – nur Orte, niemals Figuren
     oder Gegenstände und nie eine Stelle im Raum. Verlassen die Figuren den
     Raum, ist es der neue Ort: sein Handle aus dem [register] oder die
     local_ref, die du ihm in new_entities gibst. Bleiben sie, nenne den Ort
     aus [scene] wieder.“
   - Beziehungen: alles zu `scene` als Ausgabe entfällt.
   - Gemeinsamer Aufruf: derselbe Satz zum Verlassen des Raums.
3. **Figuren folgen dem Schauplatz.** Ein eigener Baustein ergänzt den
   Vorschlag nach der Umleitung und vor dem Bau der Änderungen. Für jedes
   entfernte `located_in` einer Figur oder Kreatur ohne auflösbares neues
   `located_in` derselben Figur kommt eine Beziehung zum Hauptschauplatz dazu.
   Hauptschauplatz ist der erste Eintrag von `scene`, der auf einen Ort zeigt.
   Ist er der alte Ort oder fehlt er, wird nichts ergänzt; dann greift wie
   bisher `location_without_successor`.
4. Die ergänzte Beziehung läuft durch dieselbe Prüfung wie jede andere und
   bildet mit der Entfernung ein Paar. Fällt der neue Ort weg, bleibt der alte.
5. **Meldung:** bereinigt, Bereich `removed_links`, Grund `followed_scene`, im
   Log-Tool erklärt.

## Grenzen

- Nur für Figuren und Kreaturen, nicht für Gegenstände.
- Figuren, deren alten Ort das Modell nicht entfernt, bleiben, wo sie sind.
- Kein weiterer Modellaufruf, keine Änderung an Datenbank, API und Oberfläche.

## Prüfung

- Zug wie im Testspiel mit erfundenen Namen: neuer Ort im ersten Aufruf, im
  zweiten nur Entfernungen → Schauplatz und alle Figuren am neuen Ort.
- Schauplatz unverändert → alter Ort bleibt.
- Neuer Ort genannt, aber nicht auflösbar → Figur folgt dem Schauplatz.
- Eigener, auflösbarer neuer Ort → bleibt, auch wenn der Schauplatz ein anderer ist.
- Neuer Ort des Schauplatzes fällt weg → alter Ort und alter Schauplatz bleiben.
- Szenen-Fakten laufen nach dem Wechsel ab.
- Je ein Test für 1, 2 und 3 Aufrufe.
