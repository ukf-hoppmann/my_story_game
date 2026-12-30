# Szenenbilder betreiben

Szenenbilder erzeugen zu einem Spielzug ein Bild: Ein LLM schreibt aus den
letzten Zügen einen Bildprompt, Modal (GPU-Dienst) rendert ihn. Ohne Abschnitt
`[scene_image]` ist das Feature aus; die mitgelieferte `app.toml` schaltet es
ein. Wo der Zielbetrieb Modal nicht erreichen kann, wird es abgeschaltet.
Schnittstelle: [HTTP-API](../../development/interfaces/http-api.md).

## Einschalten

In `Backend/configs/app.toml`:

```toml
[scene_image]
enabled = true
turn_window = 3          # aus wie vielen letzten Zügen der Prompt entsteht
width = 1024
height = 1024
refine = false           # nur Rückfall, solange der Admin keine Bild-Einstellung gespeichert hat
refine_model = "juggernaut-xl-ragnarok"
refine_strength = 0.35   # 0.1 – 0.8, wie stark die Verfeinerung ändern darf
compact_prompt_max_words = 60

[scene_image.modal]
url = "https://…--image-gpu.modal.run"
control_url = "https://…--image-control.modal.run"
model = "z-image-turbo"
timeout_seconds = 900
# negative_prompt = ""
# refine_negative_prompt = ""
```

Modell, LoRAs, Verfeinerung und Negativprompts legt der Admin fest (Bildkatalog importieren,
Einstellung speichern: [HTTP-API](../../development/interfaces/http-api.md), Abschnitt "Admin: image").
Spieler wählen nichts. Die Angaben oben gelten nur, solange keine Einstellung gespeichert ist.
Der Plan wird bei jeder Anfrage aufgelöst und am Bild gespeichert, zusammen mit dem
[Modal-Konto](#modal-konten). Der Prompt-Stil des Modells
(`tags` für SDXL, `sentences` für Qwen u. a.) wählt die Prompt-Aufgabe; Trigger-Wörter der LoRAs
werden am Ende angehängt. Admin-Vorgaben `image_restrictions` und `image_additions` sowie der
Genre-Stil `image_style` gehen als Systemprompt an das LLM.

Bei `enabled = true` ist `[scene_image.modal]` Pflicht (`url`, `control_url`,
`model`); unbekannte Felder und ungültige Werte lassen den Start scheitern.
`url` ist die Adresse des Kontos „Standard“ (siehe [Modal-Konten](#modal-konten)).
Die Konfiguration wird beim Start gelesen: Änderungen brauchen einen Neustart.

Der Bildprompt wird mit dem Modell der Aufgabe `scene_image` aus
`configs/llm.toml` geschrieben (Vorgabe `[task_models] scene_image` und `scene_image_prompt_tags` für Tag-Modelle und
`[generation_options.scene_image]`, danach in den Einstellungen wählbar;
Katalogeinträge mit `task = "scene_image"`).
Derselbe Aufruf schreibt bei aktiver Verfeinerung auch den Kurzprompt.

Intern ist die Erzeugung ein Composite: `GenerateSceneImage` ruft `ComposeImagePrompt`
(schreibt den Bildprompt, bei Verfeinerung zusätzlich den Kurzprompt), speichert die
Prompts, ruft `RenderImage` und speichert das Ergebnis. Fehler landen am Bild.

## Katalog, Einstellung und Anweisungen

1. **Katalog importieren:** Die echte Katalogdatei (`image-catalog.local.toml`, nicht im Repository,
   `*.local.toml` ist gitignoriert) im Admin-Bereich „Einstellungen → Bilder“ hochladen. Ein
   Beispiel mit erfundenen Einträgen steht in `Backend/configs/image-catalog.example.toml`; Format
   siehe [Konfiguration](../configuration.md). Ein wiederholter Import ist sicher.
2. **Einstellung speichern:** Bildmodell, LoRAs (bis zur Höchstzahl, Standard 6; mit Gewicht und
   Reihenfolge; je LoRA lassen sich einzelne Trigger-Wörter markieren, ohne Markierung gelten alle),
   optionale Verfeinerung (Modell, Stärke 0,1 bis 0,8) und Negativ-Prompts. Negativ-Prompts
   werden nur an Modelle mit Guidance über 0 gesendet. Jedes Speichern ist eine neue Version mit Verlauf.
3. **Anweisungen:** Im Tab „Direktiven“ gibt es „Zusatz-Prompt für Bilder“ (`image_additions`, was im
   Bild vorkommen soll) und „Einschränkungen für Bilder“ (`image_restrictions`, was nicht). Beide sind
   zu Beginn leer. Im Tab „Bildstil“ steht der Stil je Genre (`image_style`). Alles geht als Systemprompt
   an das LLM, das den Bildprompt schreibt.
4. **Prompt-Stil:** Modelle mit Stil `tags` (SDXL) bekommen eine Stichwortliste mit Wortgrenze, Modelle
   mit `sentences` (Qwen u. a.) ausführliche Sätze. Mit Verfeinerung entsteht bei `tags` kein zweiter
   LLM-Aufruf; bei `sentences` kürzt ein zweiter Aufruf. Trigger-Wörter der LoRAs stehen in beiden Stufen (Hauptprompt und Verfeinerungsprompt).
5. **Rückfall:** Ohne gespeicherte Einstellung gelten die Werte aus `[scene_image]` in `app.toml`. Passt eine
   gespeicherte Einstellung nach einem neuen Import nicht mehr zum Katalog, wird die Anfrage abgelehnt;
   der Admin korrigiert die Einstellung.

Spieler wählen nichts; der Plan wird bei der Anfrage aufgelöst und am Bild gespeichert (Modell,
Stil, LoRAs, Verfeinerung, Negativ-Prompts).

## Automatische Szenenbilder

Im Tab „Bilder“ der Einstellungen (Rolle `admin`) schaltet der Admin die Automatik
ein oder aus und legt den Abstand in Zügen fest (1 bis 50). Standard: aus, alle
5 Züge. Ein Katalog ist dafür nicht nötig. Die Regel gilt für alle Spiele, auch
laufende, ab dem nächsten Zug. Der Knopf bleibt in jedem Fall verfügbar.

- **Zählweise:** Gezählt wird ab dem Zug des letzten Bildes, ohne Bild ab der
  Eröffnung. Bei Abstand 5 und einem Bild zu Zug 7 kommt das nächste nach Zug 12.
  Ein Bild per Knopf zählt mit, ein Bild im Papierkorb nicht.
- **Auslöser:** Die Spielseite prüft die Regel, wenn ein Zug fertig wird. Ist sie
  dann geschlossen, entsteht kein Bild; der nächste fertige Zug holt es nach.
  Das bloße Öffnen einer Geschichte erzeugt nie ein Bild.
- **Fehler:** Ein fehlgeschlagenes Bild zählt als Versuch und wird nicht
  wiederholt. Lässt sich ein Bild gar nicht erst anfordern, zeigt die Spielseite
  eine Meldung; der Zug bleibt gültig.
- **Kosten:** Jedes automatische Bild kostet GPU-Zeit wie ein Knopfdruck, je
  Spiel und ohne Obergrenze.
- Bei `enabled = false` in `[scene_image]` bleibt die Automatik wirkungslos; der
  Admin-Bereich weist darauf hin.

## Versionen und Anzeige

Jede Erzeugung legt ein neues Bild an, auch mehrere zum selben Zug; nichts wird
überschrieben. Jedes Bild merkt sich den Zug, zu dem es entstand. Im Spiel zeigt
die Fließtext-Ansicht beim Scrollen das Bild des gerade sichtbaren Zuges (oder
das letzte davor), die Chat-Ansicht hängt es an die Antwort seines Zuges. Gibt
es mehrere Versionen zu einem Zug, blättert man mit den Pfeilen am Bild.

Unter jedem Abschnitt (Fließtext und Chat, auch unter der Eröffnung) sitzt ein
Bild-Icon. Es erzeugt immer eine neue Version für genau diesen Abschnitt, auch
wenn er schon Bilder hat, und auch für vergangene Züge. Der Bildprompt entsteht
dann aus den `turn_window` Zügen bis zu diesem Abschnitt, und `[world]` kommt
aus dem Weltzustand, den der Zug erzeugt hat (bei der Eröffnung der Stand vor
dem ersten Zug), nicht aus dem aktuellen. Ein Hinweis oder ein Limit dafür
gibt es nicht; jeder Klick kostet GPU-Zeit.

Ein Klick auf das Bild öffnet es groß. Dort zoomt man mit Mausrad, Pinch, den
Tasten `+`/`-` oder den Buttons (1× bis 8×), verschiebt es durch Ziehen,
wechselt per Doppelklick zwischen Einpassen und 2,5× und setzt es mit `0`
zurück.

In der Chat-Ansicht legt das Bild-Icon in der Kopfzeile das jeweils passende
Bild (wie in der Fließtext-Ansicht beim Scrollen) hinter den Chat. Das Bild
füllt die Chat-Fläche und ist sofort sichtbar, die Blasen liegen deckend davor.
Der Schieber daneben blendet die Blasen samt Text aus: ganz rechts (Standard)
sind sie deckend, nach links werden sie transparenter, ganz links sind sie weg.
Der Zustand wird nicht gespeichert und ist nach dem Neuladen zurückgesetzt.

## Was in den Bildprompt fließt

Das Prompt-LLM bekommt, jeweils als eigener Abschnitt:

- `[language]`: die Sprache der Geschichte,
- `[turns]`: die letzten `turn_window` Züge (Spielereingabe und Erzählung),
  bei einer Geschichte ohne Zug die Eröffnung. Das ist maßgeblich,
- `[world]`: Hintergrundwissen aus dem Weltzustand, nur wenn es welches gibt.
  Es enthält den Schauplatz (Name und Beschreibung) und die Figuren und
  Kreaturen, die in diesen Zügen namentlich oder über einen Alias vorkommen
  (der jüngste Zug zuerst, höchstens 6) mit Beschreibung (Aussehen, Alter),
  Zuständen und den Gegenständen, die sie besitzen.

Die Geschichte hat Vorrang: Der Abschnitt `[world]` sagt dem Modell selbst,
dass bei einem Widerspruch der Text der Züge gilt (zum Beispiel Hemd laut
Weltzustand vorhanden, im Text abgelegt). Wissen, Ziele, Weltregeln und
versteckte Fakten gelangen nie in den Bildprompt. Wie gut das Aussehen
stimmt, hängt davon ab, ob die Welt-Extraktion es in die Figurenbeschreibung
geschrieben hat.

Der Systemprompt `scene_image_prompt` erklärt `[world]` zusätzlich. Eine
bestehende Datenbank behält ihren gespeicherten Prompt: Wer die neue Fassung
möchte, setzt ihn in den Einstellungen auf den Auslieferungsstand zurück. Der
Vorrang der Geschichte steht auch ohne das in `[world]` selbst.

## Bild entfernen (Papierkorb)

Am angezeigten Bild sitzt ein kleines Papierkorb-Icon. Es legt genau diese
Version in den Papierkorb: Das Bild verschwindet aus Liste, Anzeige und
Download (`DELETE /api/v1/runs/{run_id}/scene-images/{image_id}`), bleibt aber
mit Pixeln und Prompts in der Datenbank (`scene_images.archived_at`). Ein Bild,
das noch erzeugt wird, lässt sich nicht entfernen (409
`scene_image_in_progress`); ein Bild, dessen Erzeugung als verwaist gilt (siehe
Ablauf), schon. Eine Ansicht des Papierkorbs, Wiederherstellen und endgültiges
Löschen gibt es noch nicht; ein archiviertes Bild lässt sich derzeit nur in
der Datenbank zurückholen. Auch das Zurückspulen („Ab hier neu erzählen“)
archiviert Bilder der verworfenen Züge auf demselben Weg.

## Modal-Konten

Bilder können über mehrere Modal-Konten laufen. Der Admin wählt unter
„Einstellungen → Bilder“, welches davon neue Bilder rendert. Adressen und
Proxy-Tokens gehören **nicht** in `app.toml`. Konten legst du entweder in der
Oberfläche an oder in der Datei auf dem Server.

### In der Oberfläche

Voraussetzung ist ein Schlüssel, mit dem die Zugangsdaten verschlüsselt
werden. `./story-starter upgrade` legt ihn an, wenn er fehlt, als Abschnitt
`[encryption]` in `Backend/configs/scene_image.secrets.toml` (die Datei wird
dabei notfalls erstellt). Ein vorhandener Schlüssel wird nie geändert. Ohne ihn
lassen sich keine Konten anlegen oder übernehmen. Sichere die Datei: Ohne den
Schlüssel sind die Konten in der Datenbank nicht lesbar.

- **Anlegen:** „Neues Konto“ mit Name, Adresse des Bilddienstes (HTTPS), Key
  und Secret.
- **Ändern:** Leere Felder behalten den gespeicherten Wert. Eine neue Adresse
  braucht Key und Secret erneut. Gespeicherte Werte werden nie angezeigt.
- **Prüfen:** Beim Speichern und per „Prüfen“ fragt das Backend bei Modal nach,
  ob das Token angenommen wird: angenommen, abgelehnt oder nicht erreichbar.
  Ein abgelehntes Konto bleibt trotzdem gespeichert. Ein angenommener Aufruf
  geht an den Bilddienst weiter; Modal kann ihn dafür starten, das kann Kosten
  verursachen. Mit echten Konten ist die Prüfung noch nicht erprobt.
- **Speicherung:** Adresse, Key und Secret liegen verschlüsselt in der
  Datenbank. Geht der Schlüssel verloren oder ändert er sich, sind die Konten
  als nicht lesbar markiert und müssen neu eingegeben werden.
- Löschen lässt sich ein Konto noch nicht.

### In der Datei auf dem Server

Lege `Backend/configs/scene_image.secrets.toml` an (gitignoriert; Vorlage:
`scene_image.secrets.toml.example`). Die Datei dient der ersten Übertragung:
Beim Start kopiert das Backend jedes Konto, dessen Kennung noch nicht in der
Datenbank steht, verschlüsselt dorthin. Danach änderst du es in der Oberfläche;
spätere Änderungen an diesem Abschnitt, auch an `scene_image.modal.url` für
„Standard“, wirken nicht mehr. Du kannst die Konten-Abschnitte danach löschen,
`[encryption]` muss bleiben. Ohne Schlüssel wird nichts übernommen, die Konten
der Datei lassen sich dann nur wählen und prüfen:

```toml
[accounts.privat]
label = "Privat"
url = "https://…--image-refiner-gen.modal.run"
key = "wk-…"
secret = "ws-…"

[accounts.studio]
label = "Studio"
url = "https://…--image-refiner-gen.modal.run"
key = "wk-…"
secret = "ws-…"
```

- **Kennung:** Der Teil nach `accounts.` (Buchstaben, Ziffern, `-`, `_`). Die
  gespeicherte Auswahl verweist darauf; den Anzeigenamen (`label`) kannst du
  jederzeit ändern, die Kennung nicht ohne neue Auswahl.
- **Voraussetzung je Konto:** Der Bilddienst (`image_refiner`) läuft dort, mit
  den Modellen und LoRAs aus dem Bildkatalog. Katalog und Bild-Einstellung
  gelten für alle Konten gemeinsam.
- **Ein einzelnes Konto** geht auch kurz mit `[modal]` (`key`, `secret`). Es
  erscheint als „Standard“ und nutzt die Adresse `[scene_image.modal] url` aus
  `app.toml`. Beide Formen dürfen zusammen in der Datei stehen.
- **Ohne Auswahl** gilt „Standard“, sonst das erste Konto der Datei.
- **Wirkung:** Die Datei wird bei jedem Bild neu gelesen: Ein neues Konto gilt
  sofort und wird beim nächsten Start übernommen. Getauschte Tokens gelten ohne
  Neustart nur bei Konten, die noch nicht übernommen sind.
- **Wechsel:** Die Auswahl gilt für alle Spiele ab dem nächsten Bild. Das Konto
  wird beim Anfordern am Bild gespeichert, beide Stufen (Hauptbild und
  Verfeinerung) laufen darüber. Ein Bild in Arbeit bleibt bei seinem Konto.
- **Kein stiller Wechsel:** Fehlt das ausgewählte Konto in der Datei, werden
  neue Bilder mit einer Meldung abgelehnt, bis der Admin ein anderes speichert.
  Die App nimmt nie von sich aus ein anderes Konto.
- **Fehler in der Datei** zeigt der Admin-Bereich mit Stelle, aber ohne Token;
  Bilder werden solange abgelehnt. Fehlt die Datei, schlägt eine Erzeugung mit
  einer Meldung am Bild fehl (nicht der Start).

## Ausschalten

`enabled = false` (oder den Abschnitt `[scene_image]` entfernen) und neu starten. Der Server baut dann keinen
Modal-Client, kontaktiert Modal nie, die Szenenbild-Endpunkte antworten 409
`scene_image_disabled`, `GET /api/v1/scene-images/capabilities` meldet
`enabled: false`, und das Frontend zeigt nur den Platzhalter ohne Knopf.

## Ablauf und Fehler

1. Knopfdruck (für den letzten oder einen gewählten Zug) oder fällige Automatik → Bild als `pending` gespeichert, 202.
2. Hintergrund: Bildprompt (LLM) → bei Refine Kurzprompt (LLM, ≤ 60 Wörter)
   → Modal `/generate` (Hauptmodell) → bei Refine zweiter `/generate`-Aufruf
   mit dem ersten Bild → Bild gespeichert (`ready`).
3. Jeder erwartete Fehler (LLM, Modal, Token) wird am Bild als `failed` mit
   Meldung gespeichert. Es gibt keinen automatischen Retry; ein neuer Knopfdruck
   startet neu. Kaltstart von Modal dauert etwa 40 s, ein warmer Aufruf etwa 5 s.
4. Wird der Server mitten in einer Erzeugung beendet, bleibt das Bild
   `pending`. Nach Ablauf von `2 × timeout_seconds + 120 s` gilt es als
   verwaist und blockiert den Zug nicht mehr.

## Tests

Die regulären Tests nutzen keine echte Modal-Verbindung (`httpx.MockTransport`
bzw. ein lokaler Fake-Server). Ein Livetest gegen Modal kostet Geld und läuft
nur auf ausdrückliche Freigabe.
