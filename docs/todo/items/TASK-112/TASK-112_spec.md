# TASK-112 — Provider-Adapter zu einem Satz für alle Anbieter zusammenlegen (Spec)

## Ziel

Der Code für LM Studio, Groq und Gemini steht einmal da. Abweichungen eines Anbieters oder Modells werden als Baustein übergeben, nicht als Kopie gebaut.

## Aufbau

- **Gemeinsamer Ablauf** in `infrastructure/llm/openai_compatible/`: Anbieter prüfen, Anfrage bauen, Client aufrufen, Antwort lesen, ungültige Antwort protokollieren, Fehler übersetzen.
- **Eine Klasse je Aufgabe**, fünf für Text und zwei für Bildprompts. Jede erfüllt den Port ihrer Aufgabe und nennt nur ihre Fehlermeldung.
- **Format als Baustein:** ein Paar aus „Anfrage bauen“ und „Antwort lesen“ je Aufgabe. Standard sind die heutigen `*_wire.py`-Module.
- **Anbieterliste** in `api/app.py`: Provider-ID, Anzeigename, Client und abweichende Formate. Daraus entstehen alle Adapter.

## Besonderheiten

| Abweichung | Stelle |
|---|---|
| Adresse, Schlüssel, Zeitlimit | Einstellungen des Anbieters (`settings.py`), wie heute |
| Übertragung (anderes Protokoll) | eigener Client hinter derselben Schnittstelle |
| Anfrage oder Antwort eines Anbieters | eigenes Format in der Anbieterliste |
| Anfrage oder Antwort eines Modells | eigenes Format für diese Modell-ID; geht dem des Anbieters vor |
| Ganz anderer Dienst | eigene Adapterklasse hinter demselben Port, wie heute |

Eine Sonderbehandlung wird erst eingebaut, wenn ein Modell nachweislich abweicht (`llm-integration` §4).

## Unverändert

Ports, Auswahl des Anbieters je Aufruf (`Routing*Adapter`), Fehlerarten, Meldungen und Log-Einträge der fünf Textaufgaben.

## Geändert

Ungültige Antworten bei Bildprompts erscheinen als `llm.response_invalid` im Log, ohne Antworttext.

## Tests

- Ein Satz Adaptertests, ausgeführt für jeden Anbieter; neu dabei: Zusammenfassung.
- Ein Beispielanbieter und ein Beispielmodell mit eigenem Format; die übrigen bleiben beim Standard.
