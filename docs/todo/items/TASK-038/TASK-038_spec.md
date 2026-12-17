# TASK-038 — Spezifikation

## Ziel

Der Bildprompt-Writer bekommt zusätzlich zu den letzten Zügen (Szene) einen
eigenen Abschnitt mit WorldState-Daten der Figuren, die in der Szene eine Rolle
spielen, damit dieselbe Figur über mehrere Bilder gleich aussieht.

## Vorrang der Geschichte (verbindlich)

Die Zugtexte sind die Wahrheit für das Bild. Der WorldState ist nur Ergänzung
für Dinge, die die Texte nicht sagen (Aussehen, Alter, Ausrüstung). Widerspricht
der WorldState den Texten (z. B. Hemd im WorldState vorhanden, im Text
abgelegt), gewinnt der Text. Das steht ausdrücklich im Systemprompt
`scene_image_prompt` und ist im Request durch getrennte Abschnitte
`[turns]` (maßgeblich) und `[world]` (nachrangig) sichtbar.

## Eingabe für den Prompt-Writer

- Pro ausgewählter Figur: Name (Label), Beschreibung (`WorldEntity.description`,
  dort steht Aussehen und Alter, soweit extrahiert), Zustände (`conditions`),
  Gegenstände im Besitz (`POSSESSES`-Links auf Items, mit Item-Beschreibung).
- Schauplatz: Label und Beschreibung des Szenenorts (`scene_location_ids`,
  erster Ort zuerst).
- Weitere, später zu klärende Kandidaten: Tageszeit/Wetter, Genre und Ton (Stil),
  eine feste Stil-Vorgabe pro Bildmodell (siehe TASK-040), Nebenfiguren in
  der Szene ohne eigene Entität.
- Nicht übergeben: Wissen, Ziele, `director_only`-Fakten, Weltregeln.

## Auswahl „aktuell wichtige“ Figuren

Nur Akteure (Charakter/Kreatur), die in den Zugtexten des Bildfensters
vorkommen (Namen und Aliase), plus die gesteuerte(n) Figur(en), falls im
jüngsten Zug beteiligt. Die Namensauflösung `ResolveMentionedEntities` und die
Ortsbestimmung `PopulateSceneLocations` aus der Story-Turn-Kontextauswahl
sollen wiederverwendet werden; bewusst keine Ein-Hop-Erweiterung, kein Wissen,
keine Ziele. Mit Obergrenze der Figurenzahl.

## Umsetzung (Stand)

Leaf `SelectSceneImageWorld` (Obergrenze 6, fest), Typen `SceneImageWorldContext` & Co. in `application/llm/scene_image_prompt.py`, `SceneImageJob.world`, Abschnitt `[world]` in `scene_image_wire.py` mit dem Vorrang-Hinweis. Verifiziert nur mit Tests, nicht mit einem echten LLM.

## Offen

- Obergrenze der Figuren im Bildprompt und Umgang, wenn ein Aussehen nicht
  extrahiert wurde (nichts erfinden).
- Wie gut `description` Aussehen/Alter tatsächlich enthält; gegebenenfalls
  Anpassung der Extraktion (siehe TASK-028, TASK-055).
- Verhältnis zu TASK-025 (historische Daten im Turn-Kontext).
