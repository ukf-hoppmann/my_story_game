# TASK-102 — Spezifikation

## Ziel

Feste Regeln ohne Modell fangen in der gemeinsamen Freigabe ab, was die
Auswertung vom 2026-12-24 (`TASK-083`) als offensichtlich falsch zeigt.

## Regeln

1. **Doppelter Fakt:** gleiche Aussage (ohne Groß- und Kleinschreibung,
   Leerraum und Satzzeichen am Ende), gleicher Bezug oder bei einem der beiden
   keiner. Verglichen wird mit aktiven Fakten und früheren neuen desselben
   Vorschlags. Der neue wird verworfen. Kein Doppel ist er, wenn der vorhandene
   im selben Zug entfernt wird oder abläuft, oder wenn der vorhandene nur für
   die Szene gilt und der neue dauerhaft ist.
2. **Handles im Text:** Vor allen anderen Prüfungen werden Handles dieses
   Aufrufs in Namen, Aliasen, Beschreibungen, Zuständen und Aussagen durch den
   Namen ersetzt. Ein Handle in Klammern entfällt samt Klammer. Handles von
   Beziehungen und Fakten haben keinen Namen und entfallen. Eine `local_ref`
   wird nur ersetzt, wenn sie eine Ziffer oder einen Unterstrich enthält.
   Belege bleiben unverändert.
3. **Körperteil als Gegenstand:** Ein neuer Gegenstand wird verworfen, wenn sein
   Hauptwort als ganzes Wort in einer Wortliste steht und er sonst nur
   Eigenschaftswörter oder den Namen einer Figur oder Kreatur enthält („linke
   Hand“, „Marens Hand“, „Hand von Maren“). Kein Treffer: „Handschuh“,
   „Tischbein“, „Hand aus Stein“, „Auge des Drachen“ ohne eingetragenen Drachen.
   Die Liste ist deutsch.
4. **Stilllegen trotz Nutzung:** Das Stilllegen eines Gegenstands wird verworfen,
   wenn derselbe Vorschlag ihn aktualisiert oder eine Beziehung zu ihm anlegt.
   Eine entfernte Beziehung zählt nicht.
5. **Ort ohne Ersatz:** Wird `located_in` einer Figur oder Kreatur entfernt, ohne
   dass der Vorschlag einen neuen Ort nennt, bleibt der alte. Gegenstände sind
   ausgenommen.

Jede Regel hat einen eigenen Code; verworfene Einträge laufen über
`ProposalItemDropped`, ersetzte Handles über das Ereignis aus `TASK-101`. Kein
Modelltext im Betriebs- oder Analyselog.

## Abgrenzung

- Verbraucht ein Zug einen Gegenstand und nennt einen gleichnamigen neuen, bleibt
  es bei der Umleitung (Owner, 2026-12-25). Bekommt der neue dabei eine
  Beziehung, greift Regel 4 und der vorhandene bleibt.
- Vorhandene falsche Einträge werden nicht bereinigt.

## Prüfung

Je Regel Treffer und Gegenbeispiel, dazu das Zusammenspiel mit Umleitung,
Umzug als Paar und Ablauf von Szenen-Fakten. Die geloggten Antworten vom
2026-12-24 liegen nur beim Owner; der Durchlauf damit ist optional.
