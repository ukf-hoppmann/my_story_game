# Architektur

<!-- Nur der aktuelle Stand. Historie gehört in die Tagesberichte, Begründungen in die Backlog-Notizen. Verbindliche Regeln: docs/development/architecture.md -->

## Überblick

Die Anwendung ist ein Textabenteuer mit einem Sprachmodell als Erzähler. Ein
Zug besteht aus Erzählung, Extraktion von Zustandsänderungen und deren
fachlicher Freigabe; die Anwendung besitzt den kanonischen Spielzustand, das
Modell schlägt nur vor. Hauptteile sind ein Python-Backend (FastAPI), ein
React-Frontend, PostgreSQL, Keycloak für die Anmeldung und optional Modal für
Szenenbilder. Ein editierbares Übersichtsdiagramm liegt als
[Draw.io-Datei](architecture.drawio) vor: Tabs für Überblick, Domain,
Application, den zeitlichen Ablauf eines Zugs und die LLM-Architektur.

Dieselbe Extraktion erfasst auch die Welt beim Spielstart, angewendet auf eine
leere Welt und mit einer zusätzlichen Prompt-Aufgabe für die Eröffnung
(`worldstate_extraction_opening`). Sie läuft standardmäßig in drei gleichzeitigen Modellaufrufen
(Entitäten und Schauplatz, Beziehungen, Fakten), deren Ergebnisse vor der
Freigabe zusammengeführt werden (`[extraction] parts`, siehe
[Konfiguration](configuration.md)).
Die Extraktion bekommt nach der Erzählung einen eigenen Weltausschnitt: ein
Register mit allen aktiven Einträgen (höchstens 100) und Einzelheiten nur zu
dem, was die neue Erzählung nennt, zur Spielerfigur, zum Schauplatz und zu deren
direkten Nachbarn (siehe
[Story-Turn-Ablauf](../development/interfaces/llm-integration.md#story-turn-pipeline)).

## Leitgedanken

Das Ziel ist kein möglichst kompliziertes Architekturmuster, sondern dass eine
Änderung möglichst wenige Stellen berührt und jeder Baustein für sich
verständlich und testbar bleibt.

- **Fachliche Bereiche statt Sammelklassen:** Die Application ist nach
  Aufgaben gegliedert (Zustandsverwaltung, Zug spielen, Extraktion, …), jeweils
  mit kleinen Operationen. Getrennt wird, wenn Teile unabhängig geändert,
  ersetzt oder getestet werden sollen, nicht um des Musters willen.
- **Einheitlicher Aufruf, konkrete Daten:** Jede Operation hat `apply`; Eingabe
  und Ergebnis sind konkret typisiert. Ein erwartetes Ergebnis ist entweder
  `Success` mit Daten oder `Failure` mit einem konkreten Fehler, nie ein
  Antwortbeutel mit optionalen Feldern
  ([Kompositionsbegriffe](../development/interfaces/application-composition.md)).
- **Sichtbar zusammengesetzte Abläufe:** Die Composition Root verdrahtet
  konkrete Implementierungen, eine Policy entscheidet, *wann* etwas fachlich
  passiert, ein Workflow legt die Reihenfolge fest, eine Operation erledigt
  genau einen Schritt. Die Verdrahtung wird nicht zum Gehirn der Anwendung. Keine Operation
  erzeugt sich ihre Bausteine selbst: Sie bekommt sie übergeben, und die
  Standardzusammenstellung steht in einer benannten Builder-Funktion, die App,
  Tests und Werkzeuge gemeinsam benutzen.
- **Austauschbare Infrastruktur:** Die Application beschreibt über schmale
  Ports, was sie braucht (Spielstand lesen, speichern, Modell aufrufen);
  Datenbank-, Datei- und Modelladapter erfüllen sie. Es gibt bewusst kein
  universelles `IDataSource`.
- **Architektur bleibt veränderbar:** Passt eine Anforderung nicht in die
  Regeln, wird sie nicht umgangen; zuerst wird beschrieben, welche Regel nicht
  passt und wie der Vertrag erweitert werden soll, und der Projekteigner
  entscheidet.

Domainmodell und Persistenz im Detail:
[domain-model.md](../development/interfaces/domain-model.md),
[persistence.md](../development/interfaces/persistence.md).

## Komponenten

| Komponente | Verantwortung | Ort |
|---|---|---|
| Domain | Spielzustand (`WorldState`, `StoryState`, `GameConfiguration`), Invarianten, Vorschlags- und Freigabegrenze | `Backend/src/story_game/domain` |
| Application | Kleine Operationen mit `apply` und Ports: Vorschlag/Bestätigung, Zug spielen, Extraktion, Zusammenfassung, Szenenbild, Prompt- und Modellverwaltung, Anmeldung und Sitzung | `Backend/src/story_game/application` |
| API | HTTP-Adapter: Router, Schemas, Fehler-Mapping, Sitzungs-Cookie, Rolle `admin` | `Backend/src/story_game/api` |
| Infrastruktur | Postgres-Adapter und Migrationen, LLM-Adapter (LM Studio, Groq, Gemini), Modal-Bildadapter, Anbieter der Anmeldung (OIDC), Konfiguration, Diagnose-Adapter | `Backend/src/story_game/infrastructure` |
| Utils | Technische Bausteine ohne Spielbezug, von jeder Schicht nutzbar; derzeit der Logging-Baukasten ([Logging](operations/logging.md)) | `Backend/src/story_game/utils` |
| Prompts | Prompt-Paket `story.base`/`1` als TOML; Quelle für den ersten Import in die Datenbank | `Backend/prompts` (optionale Varianten: `story.base/sets/<label>.toml`; `story.base/backup/` wird nicht geladen) |
| Web-Frontend | React, Redux Toolkit (RTK Query), react-router; Routen Landing, Bibliothek, Wizard, Play, Einstellungen | `Frontend-Web/src` |
| Android-App (eigene Oberfläche, im Aufbau) | Capacitor-App mit React; zeigt eigene Ansichten und nutzt `api`, `features`, `components`, `icons`, `utils`, `i18n`, `styles` des Web-Frontends; Sitzung verschlüsselt mit dem Android Keystore, ab Android 11 mit Gerätesperre erst nach Fingerabdruck oder Sperre lesbar ([Bau](../../apk/README.md)) | `apk/src`, `apk/android` |
| Android-Hülle (bisherige App) | Hülle (Trusted Web Activity), die das Online-Frontend ohne Browserleiste öffnet; kein eigener Programmcode, importiert nichts aus Frontend oder Backend. Zusammengehörigkeit: `Frontend-Web/public/.well-known/assetlinks.json` ([Betrieb](operations/android-app.md)) | `apk/app` |
| Keycloak | Anmeldung (OIDC) und Realm-Rolle `admin`; Realm-Import | `configs/keycloak` |
| nginx | Lokaler Proxy: `storygame.localhost` (Frontend, unter `/api/` das Backend), `backend.storygame.localhost` (Backend direkt, z. B. Swagger), `auth.storygame.localhost` (Keycloak) | `configs/nginx` |
| Story-Starter | CLI für den lokalen Compose-Stack | `story-starter`, `compose.yaml` |

## Datenfluss

Das Backend meldet den Nutzer beim Anbieter an (Keycloak, über OpenID Connect)
und merkt sich die Sitzung in PostgreSQL. Der Browser hat nur ein Cookie mit
einer zufälligen Kennung, das er bei jeder Anfrage mitschickt; Tokens bekommt er
nie. Abmelden löscht die Sitzung und wirkt damit sofort in allen Tabs. Was an
einem Anbieter besonders ist (Adressen, Rollen- und Namensfeld), steht in einem
kleinen Profil in `infrastructure/auth`; ein weiterer Anbieter braucht nur ein
weiteres Profil. Die Landing-Page ist ohne Anmeldung erreichbar; wer eine andere
Seite ohne Sitzung öffnet, kommt direkt zur Anmeldung und danach auf diese Seite.
Endet die Sitzung bei offener Seite, erscheint die Landing-Page.

Für die Android-App mit eigener Oberfläche gibt es einen zweiten Weg durch
dieselbe Anmeldung. Der Anbieter fragt dabei immer nach den Zugangsdaten. Das
Backend führt danach mit einem Einmal-Code in die App zurück, den nur die App
mit ihrem Geheimnis gegen eine Sitzung tauschen kann. Die App schickt deren
Token als Kopfzeile statt eines Cookies. Diese Sitzung gilt 90 Tage ab der
letzten Nutzung und hat keine Admin-Rechte.

Ein Zug läuft in der Application als sichtbar
zusammengesetzte Kette: Kontext auswählen → Erzählung erzeugen → Änderungen
extrahieren → fachlich prüfen und freigeben → speichern. Bei eingeschalteten
Quests läuft neben der Extraktion ein Aufruf zur Hauptquest (siehe unten). Ein fälliges
Zusammenfassungssegment entsteht vor dem Speichern, je nach Einstellung neben der
Extraktion oder danach; wie viele Modellaufrufe zugleich laufen, ist ebenfalls
[einstellbar](configuration.md). Ob ein Segment fällig ist und welche Züge es
abdeckt, entscheidet eine Policy; ein neues Segment schließt immer an das letzte
an (höchstens 20 Züge), auch nach einer gescheiterten Zusammenfassung. Beim
Erzählen gehen alle noch nicht zusammengefassten Züge im Wortlaut mit
(mindestens die letzten zwei, höchstens die letzten 20). Die
Eingabe wird vorher gespeichert
(`SubmitStoryTurn`); der Zug selbst läuft danach in einem Hintergrund-Thread
(`BackgroundTurnRunner`, ein Thread-Pool je Backend-Prozess), nicht im
HTTP-Request. Das Frontend fragt den Status der Eingabe ab. Im Reiter „Story-Einstellungen“ eines laufenden Spiels lässt sich das Story-Profil dieses Laufs ändern (Voreinstellungen, Einzelwerte, Genre, Ton, Inhaltsprofil, Perspektive, Spielerfreiheit; die Steuerung bleibt fest). „Übernehmen“ schreibt über `PATCH …/configuration` eine neue Revision und gilt ab dem nächsten Zug; während eines laufenden Zugs ist es gesperrt, ein Zurückspulen behält die Einstellungen. Im Reiter „Welt“ lassen sich Name, weitere Namen (Aliase), Beschreibung und Steckbrief einer Figur (Alter, Geschlecht als Auswahl, Aussehen, Hintergrund, Charakterzüge, Fähigkeiten; alles freiwillig) ändern; das schreibt ebenso eine neue Revision ohne Zug, ist während eines Zugs gesperrt und bleibt beim Zurückspulen erhalten. Züge füllen nur leere Felder des Steckbriefs, ein ausgefülltes ändert kein Zug. Einen Namen vom Nutzer ersetzt ebenfalls kein Zug. Neben dem Eingabefeld steht ein Knopf, dessen Text mit dem Feld wechselt: Mit Text heißt er „Handlung ausführen“, bei leerem Feld „Weitererzählen“ und lässt die Geschichte ohne eigene Eingabe weiterlaufen (nur per Klick, nicht mit Enter): ein normaler Zug mit `player_input: null`, der statt der Eingabe die Anweisung `story_continuation` an das Modell schickt; der Verlauf zeigt dafür keine Aussage des Spielers. An jedem Prompt eines Laufs mit genau einem Mitglied (außer solange eine Eingabe läuft) bietet es „Ab hier neu erzählen“ an: ein Icon-Button, der den Prompt in das normale Eingabefeld schreibt (bearbeitbar, mit Hinweis, wie viele spätere Züge archiviert werden, und Abbrechen); beim Absenden ruft das Frontend den Replay-Endpunkt statt eines neuen Zugs auf, danach lädt es den Lauf neu und fragt die zurückgegebene Eingabe wie bei einem neuen Zug ab. Offene Ziele stehen immer im Kontext, zusammen mit den Figuren, denen sie gehören; beendete nie, und bei ausgeschalteten Quests keines. Der Kontext enthält Fakten und Wissen
ohne Filter nach Sichtbarkeit; verdeckte Fakten gehen derzeit unmarkiert in den
Prompt (Kennzeichnung offen, TASK-080). Die vorgeschlagenen
Fakten und Entitäten können als nicht mehr aktiv markiert werden
(`inactive_at`, die Zugnummer; `NULL` = aktiv, TASK-093). Gehen mehr
als 20 Fakten in den Kontext, bleiben die neuesten. Sie bleiben im
Weltzustand als Historie, fallen aber aus allen Eingaben für Prompts
heraus (Kontextauswahl, Extraktions-Projektion, Szenenbild); Beziehungen und
Fakten an einer nicht aktiven Entität bleiben unverändert und werden
mit ausgeblendet. Neue Bezüge auf einen nicht aktiven Eintrag lehnt die
Domäne ab, ein Schauplatz der Szene lässt sich nicht deaktivieren. Die
Markierung ist umkehrbar (eigene Operation zum Reaktivieren) und kein
Löschen; „unwahr geworden“ bleibt `RemoveFact`. Das Modell meldet verbrauchte oder zerstörte Gegenstände
über das Feld `deactivated_entities` der Zug-Extraktion (nur Gegenstände, mit
Beleg, TASK-094). Neue Fakten eines Zugs ordnet das Modell nach Lebensdauer
ein (momentan, Szene, dauerhaft), im Zug und beim Spielstart: Momentanes wird nicht gespeichert, und
Szenen-Fakten setzt die Freigabe ohne Modellaufruf auf nicht aktiv, sobald der
bisherige Hauptort nicht mehr zur Szene gehört (TASK-095,
[`story-turn` Regel 4](../development/architecture/story-turn.md)). Auch Zustände ordnet das Modell ein, bei Zügen
und beim Spielstart: Gespeichert wird nur Anhaltendes. Ein Zug ergänzt oder beendet
einzelne Zustände, alles übrige bleibt; „X“ und „X (Zusatz)“ gelten dabei als derselbe
Zustand; die Beschreibung einer vorhandenen Entität
ändert kein Zug (TASK-101). Fortsetzungsoptionen eines Zugs gehen nur an den Client und werden nicht
gespeichert. Ist das globale Welt-Tracking aus (vorläufige
Ausnahme für schwache lokale Modelle, Scope `llm-integration` §6c), entfallen
in Zügen Extraktion und Freigabe: Ein Zug speichert eine leere Änderungsmenge,
die Welt bleibt auf ihrem letzten Stand. Eine Policy liest die Einstellung bei
jedem Zug neu. Der Spielstart erfasst die Welt immer, unabhängig vom Schalter. Die Freigabe (`ApproveWorldChanges`, gemeinsam für Züge und den Spielstart) prüft jeden Eintrag
des Vorschlags einzeln, in festen Schritten: Zuordnen, Bauen, Verbleib von
Gegenständen klären, Gruppieren, Anwenden, Berichten ([Katalog](../development/interfaces/catalog-application.md)). Eine neue Entität, die es schon gibt, wird nicht
angelegt: erkannt an Name oder Alias (gleiche Art), sonst daran, dass das Modell
selbst das Handle der vorhandenen nennt (`same_as`). Alles, was auf sie zeigt,
zeigt auf die vorhandene, ihre übrigen Namen werden Aliase. Updates löschen
keine Aliase. Steht eine Figur unter einer Bezeichnung in der Welt („hagere
Frau“) und nennt ein Zug ihren Eigennamen (`new_name` am Update), wird er einmal
ihre Bezeichnung und die alte ein Alias; jeder weitere Name wird nur Alias
(`NameCharacters`). Fürwörter, Umschreibungen und Namen anderer Figuren zählen
nicht. Namen und Aliase aus den Updates gelten schon im selben Zug beim
Wiedererkennen, sodass eine zugleich vorgeschlagene neue Figur dieses Namens
umgeleitet wird. Ein Eintrag mit unbekannter Referenz oder verletzter
Domänenregel fällt mit allem weg, was an ihm hängt (Beziehungen, Fakten und
Szene einer verworfenen neuen Entität); ein Ortswechsel gilt als Paar,
Widersprüche im selben Vorschlag verwerfen beide Einträge (außer beim Verbleib
eines Gegenstands, siehe unten), alles Übrige wird übernommen (TASK-091). Feste Regeln ohne Modell fangen offensichtlich Falsches
ab (TASK-102): Handles des Aufrufs und Kürzel neuer Einträge in zu speichernden
Texten werden durch den Namen ersetzt, Handles von Beziehungen und Fakten entfernt;
gleiche Fakten (auch wenn nur einer die Figur angibt) und Beziehungen, neue
Gegenstände, die nur ein Körperteil oder eine Geste einer Figur sind (feste
Wortliste, auch ohne Figurennamen wie „linke Hand“ oder „Hand-Berührung“), das
Stilllegen eines Gegenstands, über den derselbe Vorschlag etwas Speicherbares
ändert, und das Entfernen eines Verbleibs ohne neuen werden verworfen. Hat im selben Zug der Schauplatz gewechselt, folgt die Figur ihm,
statt am alten Ort zu bleiben (`FollowScene`). Jeden neuen Gegenstand ordnet
das Modell außerdem ein, im Zug und beim Spielstart (`item_type`): eigenständiges Ding, Teil von etwas, Wirkung,
Geste oder Kulisse. Als Ding zählt laut Prompt auch fest Eingebautes, das für die
Handlung wichtig ist. Gespeichert wird nur ein Ding; was es schon gibt, wird vorher
umgeleitet. Ein Schiff oder Haus, in dem die Handlung spielt, ist laut Prompt ein Ort;
ein Raum darin liegt über `located_in` in ihm. Nennt ein Zug einen Szenen-Fakt als dauerhaft, entsteht ein
dauerhafter Fakt; der alte endet mit der Szene.

Jeder aktive Gegenstand hat genau einen Verbleib: einen Besitzer (`possesses`),
einen Ort (`located_in`) oder einen Behälter (`contains`) (STORY-024). Der alte
geht nur zusammen mit einem brauchbaren neuen. Nennt ein Vorschlag mehrere,
zählt der letzte Besitzer, sonst der letzte Ort oder Behälter; ein neuer
Besitzer ersetzt den alten Verbleib auch ohne Entfernen, ein neuer Ort beendet
einen Besitz nur, wenn der Vorschlag diesen Besitz entfernt. „Der Becher auf der
Truhe“ übernimmt den Verbleib der Truhe. Ein neuer Gegenstand ohne Verbleib
liegt am Haupt-Schauplatz; kommt er dabei nur in wörtlicher Rede vor, wird er
nicht angelegt. Wechselt der Schauplatz, wird ohne Modell stillgelegt, was ohne
Besitzer am verlassenen Ort liegt, samt Inhalt; nennt ein späterer Zug
denselben Namen am selben Ort, wird der alte Gegenstand wieder aktiv statt neu
angelegt. Beim Spielstart passt ein Schauplatz auch über Name oder Alias; nennt
die Eröffnung ihn nur dort, wird er als Ort angelegt.

Die Extraktion sagt zu Fakten auch, wer sie kennt oder gerade erfährt, und ob die
Erzählung sie geheim hält. Die Freigabe prüft jeden Wissenseintrag einzeln und
berechnet die Sichtbarkeit ohne Modell: nicht geheim = öffentlich; geheim =
„Spieler bekannt“, wenn eine Spielerfigur davon weiß, sonst „einer Figur bekannt“
(die erste Wissende), sonst „nur Spielleitung“. Die Bestätigung im Wizard behält
das Wissen und berechnet die Stufe mit den gewählten Rollen neu. Im Story-Prompt
und im Weltausschnitt der Extraktion steht an jedem Fakt, wer davon weiß.

Zeigt die Erzählung, dass eine Figur etwas vergessen hat (Gedächtnisverlust, ein
Zauber), bleibt der Fakt in der Welt. Der Wissenseintrag behält seinen Platz und
bekommt die Nummer des Zuges als „vergessen“; er zählt dann nicht mehr und steht
in keinem Prompt. Erfährt die Figur es erneut, gilt der Eintrag ab diesem Zug. Die
Stufe eines geheimen Fakts richtet sich nach denen, die ihn noch kennen; ein
öffentlicher bleibt öffentlich. Lernt und vergisst eine Figur denselben Fakt im
selben Zug, fällt beides weg. Beim Spielstart wird Vergessen nicht übernommen
([`story-turn` Regel 4](../development/architecture/story-turn.md)).

Der Spielstart nutzt dieselbe Freigabe als eigenen
Schritt (`ApproveInitialWorld`) nach der Extraktion: Auch dort fallen nur die
unbrauchbaren Einträge weg, zum Beispiel ein überstimmter Besitzer;
eine Mindestmenge gibt es nicht. Im Player Mode darf die eigene Figur im Wizard
leer bleiben: Dann nimmt das Modell die Hauptfigur aus der Prämisse, und der
Spieler wählt sie im Vorschlag aus (ein bloßes „Ich“/„Du“ ist vorausgewählt).
Ist eine Figur angelegt, gleicht danach `ReconcileSeedCharacter` die im
Wizard angelegte Figur (Player Mode) mit der Welt ab: Gibt es schon eine Figur
mit diesem Namen oder Alias, bleibt sie und übernimmt die Beschreibung und die
ausgefüllten Felder des Steckbriefs. In
Ich- und Du-Perspektive wird sonst die vom Modell erzeugte Erzählerfigur
(„Ich“, „Du“) zusammengeführt: Sie trägt dann den Namen der angelegten Figur,
das alte Label wird Alias, Beziehungen und Fakten bleiben. Den Namen der
angelegten Figur ändert kein Zug. Sonst wird die Figur
neu angelegt; ein Duplikat entfernt man bei der Bestätigung. Dort lassen sich
auch Beschreibung und Steckbrief jeder Figur ändern. Auch diese Figur
bleibt neutral, bis sie bei der Bestätigung zur Spielerfigur wird. Neue Figuren, die die Freigabe eines Zugs anlegt, bekommen wie beim
Spielstart die neutrale Akteursrolle (damit sie Gegenstände besitzen können);
Orte, Gegenstände, Kreaturen und Fraktionen bleiben ohne Rolle. Bestehende
Spielstände werden nicht migriert: Figuren aus früheren Zügen behalten ihre
fehlende Rolle (Entscheidung des Owners, TASK-090).

Bei eingeschalteten Quests (Schalter `quests_enabled` je Spiel) leitet ein
eigener Aufruf mit dem Story-Modell die erste Hauptquest aus Startidee und
Eröffnung ab, derselbe wie im laufenden Spiel. Er läuft gleichzeitig mit der
Extraktion, soweit die Einstellung es zulässt, auch bei ausgeschaltetem
Welt-Tracking. Auch der
Titelvorschlag für das Spiel kommt mit der Eröffnung; fehlt er, gilt „Neue
Geschichte“ mit Datum. Eine Quest
hat ein bis drei **Etappen** mit Text und Anzahl (1 bis 5); meistens ist es
genau eine mit Anzahl 1. Unbrauchbares in den Etappen kostet nie die Quest: Es
gilt dann eine Etappe aus dem Titel. Der Wizard zeigt die Quest im letzten
Schritt; Titel, Beschreibung und die Anzahl je Etappe sind dort änderbar, leere
Texte werden abgelehnt. Etappen lassen sich entfernen, bis auf die letzte. Ihre
Texte sind in der Oberfläche überall fest, und ergänzen lassen sie sich dort nicht. Beim Bestätigen wird daraus ein offenes Hauptziel, das allen als
Spieler bestätigten Figuren gehört; ist in der Regie keine markiert, gehört es
niemandem. Scheitert der
Aufruf zweimal, gibt es den Vorschlag ohne Quest, und der Fehler wird
protokolliert.

Im Zug fragt ein eigener Aufruf mit dem Modell der Extraktion, was die neue
Erzählung für die Etappen der offenen Hauptquest abschließt, oder ob sie die
Quest scheitern lässt. Er bekommt nur die Erzählung und die Quest mit dem schon
Gezählten, nicht die Eingabe und nicht die Welt. Das Modell meldet nur; gezählt
und beendet wird vom Spiel: höchstens ein Eintrag je Etappe und Zug, nichts
ohne Belegsatz, nichts doppelt. Erst wenn alle Etappen voll sind, ist die Quest
erledigt; ein Scheitern braucht einen Belegsatz (`goal_end_without_quote`). Das Ende
und das Gezählte gehen durch die gemeinsame Freigabe und werden mit dem Zug
gespeichert. Der Aufruf wird einmal wiederholt; scheitert er auch dann, gilt
der Zug, und die Ziele bleiben. Ist keine Hauptquest offen, läuft er nicht.
Ohne Quests oder ohne Welt-Tracking läuft er auch nicht.

Damit sich die Welt nicht ansammelt, räumt ein Zug mit fälliger Zusammenfassung
auf (nur bei eingeschaltetem Welt-Tracking). Die Anwendung wählt ohne Modell die
dauerhaften Fakten und die Gegenstände aus, die lange genug dabei sind (Fakten
10, Gegenstände 5 Züge; dafür merken sich beide den Zug, seit dem sie aktiv
sind, Einträge aus älteren Spielen gelten als alt). Ein eigener Aufruf mit dem
Modell der Extraktion (Aufgabe `world_tidy`, nie mit der Spielereingabe) nennt,
was erledigt, überholt oder belanglos ist. Die Freigabe verwirft, was derselbe
Zug benutzt, und entfernt höchstens 5 Fakten und 3 Gegenstände je Durchgang.
Entferntes wird nur als nicht mehr aktiv markiert; bei Gegenständen wird der
Grund gespeichert. Verbrauchtes oder Zerstörtes kommt nie zurück. Ein neuer
gleichnamiger Gegenstand holt einen alten zurück, wenn dessen Ort am Schauplatz
ist, einen aufgeräumten auch über seinen früheren Besitzer. Ein gescheiterter Aufruf
kostet nie den Zug. Figuren, Orte, Beziehungen, Ziele und Weltregeln räumt
niemand auf. Verbindlich: [`story-turn` Regel 4](../development/architecture/story-turn.md),
[`llm-integration` §6e](../development/architecture/llm-integration.md), Details:
[llm-integration.md](../development/interfaces/llm-integration.md).

Von allein entsteht keine neue Hauptquest. Der Spieler lässt sich eine
vorschlagen: Ein Aufruf mit dem Story-Modell leitet sie aus Prämisse,
Zusammenfassungen und letzten Zügen ab und speichert nichts. Erst „Starten“
legt sie als neuen Stand ohne Zug an, mit den Änderungen des
Spielers an Titel, Beschreibung und Etappen. Sie gehört allen Spielerfiguren.

Den Knopf „Neue Hauptquest starten“ gibt es auf der Seite „Ziele“, solange keine
Hauptquest offen ist. Endet eine Quest in einem Zug, steht er auch in einer Karte
unter dem letzten Abschnitt. Ein Vorschlag bleibt beim Wechsel zwischen
Geschichte und „Ziele“ stehen und verfällt mit dem nächsten Spielstand.

Außerhalb eines Zugs kann der Spieler ein offenes Ziel aufgeben, ein beendetes
wieder öffnen (eine erledigte Quest verliert dabei den zuletzt gezählten
Eintrag), bei einem offenen Ziel die Anzahl je Etappe ändern
und Etappen entfernen, einen falsch gezählten Eintrag
entfernen und die offene Hauptquest noch einmal prüfen lassen (Züge seit Beginn,
höchstens die letzten 20; dabei dürfen je Etappe mehrere Einträge dazukommen).
Als erledigt markieren kann der Spieler ein Ziel nicht. Eine Änderung ist ein
neuer Stand ohne Zug.

Alle Modellaufrufe laufen über Ports; Modell, Temperatur und
Ausgabelänge je Task löst ein Resolver bei jedem Aufruf aus der Datenbank
und dem Katalog in `llm.toml` auf. Szenenbilder laufen asynchron: die API
antwortet mit 202, ein Hintergrundschritt erzeugt über das Modell den Bildprompt,
Modal rendert das Bild, der Client fragt den Status ab. Das Bildmodul ist ein Composite:
`ResolveImageGenerationPlan` löst beim Anfordern aus Admin-Einstellung und Bildkatalog den Plan auf
(Modell, LoRAs, Verfeinerung, Negativ-Prompts, dazu das gewählte Modal-Konto) und speichert ihn am Bild; `GenerateSceneImage`
ruft dann `ComposeImagePrompt` (je nach Prompt-Stil des Modells Stichworte oder Sätze, mit
Admin-Direktiven und Genre-Stil) und `RenderImage`. Einzelne Teile lassen sich austauschen.
Automatische Szenenbilder sind davon getrennt: Das Backend speichert nur die Regel (an/aus, alle
x Züge), der Play-Screen prüft sie nach jedem fertigen Zug und stellt dieselbe Anfrage wie der Knopf.
Weder der Zug-Ablauf noch die Bilderzeugung kennen die Automatik.

## Zustand und Speicherung

PostgreSQL ist der einzige persistente Speicher
([persistence.md](../development/interfaces/persistence.md)):

- Spielzustand als unveränderliche Revisionen je Lauf (`game_runs`,
  `game_state_revisions`, `world_*`, `story_turns`, `story_summary_segments`).
- Spielereingaben (`player_inputs`, außerhalb des Spielzustands): jede Eingabe
  wird vor dem ersten LLM-Aufruf mit Status `pending` gespeichert; der
  Zug-Commit setzt sie atomar auf `done`, ein fehlgeschlagener Zug (auch ein
  LLM-Timeout) auf `failed` mit Fehlerart und Meldung. Beim Start des Backends
  werden noch laufende Eingaben auf `failed` (`interrupted`) gesetzt; ein
  halber Zug wird nie fortgesetzt. Lässt der Spieler die Geschichte ohne
  Eingabe weiterlaufen, ist der Text `NULL` (hier und in `story_turns`;
  Migration `022_turns_without_player_input.sql`), nie leer und nie ein fester
  Ersatztext.
- Zurückspulen (Backend-Grundlage von „Ab hier neu erzählen“): `rewind` im
  Store schreibt in einer Transaktion eine neue Revision als Kopie des Standes
  vor der gewählten Eingabe (Konfiguration bleibt die aktuelle) und archiviert
  spätere Züge, Eingaben, Zusammenfassungs-Abschnitte und Szenenbilder
  (`archived_at`, nichts wird gelöscht; Migration `011_archiving.sql`). Erlaubt
  nur in Läufen mit einem Mitglied und ohne laufende Eingabe
  (`RewindStoryToInput`). `ReplayStoryInput` setzt darauf „Ab hier neu
  erzählen“ auf: unveränderter Text öffnet dieselbe Eingabe wieder
  (`pending`), geänderter Text archiviert die alte und legt eine neue an. Das
  Zurückspulen und das Setzen der Eingabe passieren in **einer**
  Datenbank-Transaktion (ein Absturz dazwischen hinterlässt keinen
  zurückgespulten Lauf ohne offene Eingabe); der Hintergrund-Zug startet erst
  nach dem Commit. Eine fehlgeschlagene Eingabe (ohne Zug) wird ohne
  Zurückspulen wieder geöffnet oder ersetzt.
- Szenenbilder (`scene_images`, außerhalb des Spielzustands).
- Globaler Schalter für Welt-Tracking (`world_tracking_setting`, höchstens
  eine Zeile; ohne Zeile ist Tracking an).
- Intervall der Zusammenfassung (`story_summary_setting`, höchstens eine Zeile;
  ohne Zeile gilt `app.toml`).
- Ablauf eines Zuges (`turn_schedule_setting`, höchstens eine Zeile; ohne Zeile
  vier gleichzeitige Modellaufrufe, Zusammenfassung parallel).
- Regel für automatische Szenenbilder (`scene_image_automation_setting`,
  höchstens eine Zeile; ohne Zeile ist die Automatik aus).
- Gewähltes Modal-Konto (`image_account_selection`, höchstens eine Zeile; ohne
  Zeile das erste eingerichtete Konto).
- In der Oberfläche angelegte Modal-Konten (`image_accounts`): Name sowie
  Adresse und Token, verschlüsselt mit dem Schlüssel aus `scene_image.secrets.toml`. Konten aus
  `scene_image.secrets.toml` stehen nur in der Datei.
- System-Prompts (`system_prompts`) und Modellwahl je Task
  (`llm_task_settings`): append-only, je Eintrag genau eine aktive Version;
  beim ersten Start aus TOML übernommen, danach gilt die Datenbank.
- Migrationen liegen unter
  `Backend/src/story_game/infrastructure/persistence/postgres/migrations` und
  laufen beim Start, wenn `STORY_GAME_AUTO_MIGRATE` gesetzt ist.

Vorschläge vor der Bestätigung liegen nur im Prozessspeicher (30 Minuten).
Die zuletzt vorgeschlagenen Fortsetzungen (nicht kanonisch) liegen als
Spalte am Run und werden mit jedem Zug ersetzt und beim Zurückspulen geleert.
Provider-URLs, Secrets und der Modellkatalog bleiben in Dateien
([Konfiguration](configuration.md)). Im Browser liegen nur Komfortwerte
(`localStorage`, z. B. Fließtext-/Chat-Ansicht und Schriftgröße).

## Wichtige Entscheidungen

| Entscheidung | Kurzer Grund | Verweis |
|---|---|---|
| Komponierbare Operationsarchitektur mit `apply` und typisierten Ergebnissen | Wenige Änderungsstellen, testbare Bausteine | [Architekturregeln](../development/architecture.md), TASK-006 |
| Anwendung besitzt den Zustand, das Modell schlägt nur vor | Konsistenz und Freigabegrenze | [domain-model.md](../development/interfaces/domain-model.md), [Scope story-turn](../development/architecture/story-turn.md) |
| Ein Zug wird atomar gespeichert; ein gescheiterter Zug hinterlässt nichts | Spielstand bleibt konsistent, kein Wiederaufnehmen halber Abläufe | [Scope persistence](../development/architecture/persistence.md) |
| Zusammenfassung als Kette unveränderlicher Segmente | Zahl der Segmente pro Zug unabhängig vom Intervall | TASK-032 |
| Szenenbilder abschaltbar und nicht Teil des Spielzustands | Zielbetrieb erreicht Modal ggf. nicht | [Scope llm-integration §7](../development/architecture/llm-integration.md#7-extensibility-without-a-universal-model-service), STORY-012 |
| Automatische Szenenbilder löst das Frontend aus, gezählt ab dem letzten Bild | Lose Kopplung: Zug-Ablauf und Bilderzeugung bleiben unberührt; verpasste Bilder werden nachgeholt | [TASK-039](../todo/items/TASK-039/TASK-039_notes.md) |
| Prompts und Modellwahl in der Datenbank, Bearbeitung nur mit Rolle `admin` | Änderung zur Laufzeit ohne Neustart, mit Verlauf | [Scope llm-integration §2–3](../development/architecture/llm-integration.md#2-application-owned-prompt-meaning), STORY-013 |
| Neue Optionen nur für Genre, Ton und Prosastil | Struktur der Prompts bleibt serverbestimmt | [http-api.md](../development/interfaces/http-api.md), [Scope prompt-profile](../development/architecture/prompt-profile.md) |

## Verbindliche Regeln

Die Regeln für die KI stehen in [architecture.md](../development/architecture.md)
(Wurzelregeln) und in den Scopes darunter:

| Scope | Gegenstand |
|---|---|
| [llm-integration](../development/architecture/llm-integration.md) | Modellaufrufe, Prompt-Aufbereitung, Provider-Adapter, Extraktion, Vorschlagsbestätigung, abschaltbares Welt-Tracking |
| [story-turn](../development/architecture/story-turn.md) | Kontextauswahl, Extraktion, Freigabe und Zusammenfassung eines Zugs |
| [persistence](../development/architecture/persistence.md) | Atomarer Zug-Commit, Revisionen, nur anhängender Erzähltext |
| [prompt-profile](../development/architecture/prompt-profile.md) | Promptprofil eines Spiels, seine Prüfung und das Prompt-Paket |
| [frontend](../development/architecture/frontend.md) | Web-Frontend: Importrichtung (per Test geprüft), Komponenten und Hooks, Serverdaten, Spielregeln im Backend, Texte aus den Übersetzungsdateien |

Die Schnittstellenbeschreibungen und Kataloge wiederverwendbarer Bausteine
stehen im [Index](../development/interfaces.md).
