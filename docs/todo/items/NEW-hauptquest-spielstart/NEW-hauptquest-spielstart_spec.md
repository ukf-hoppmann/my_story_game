# NEW-hauptquest-spielstart — Spezifikation

Verhalten und Regeln stehen in der Spec von `STORY-026`. Hier steht, was dieser
Task davon liefert, und die Schnittstellen, an die sich Backend und Frontend
halten. Beide werden getrennt gebaut; Namen und Formen sind deshalb verbindlich.

## Umfang

- Quests je Spiel ein- und ausschalten, im Wizard und im laufenden Spiel.
- Die Eröffnung liefert eine Hauptquest, der Wizard zeigt sie, das Bestätigen
  speichert sie, das Feld neben der Geschichte zeigt sie.
- Das vollständige Datenmodell für Ziele, damit die folgenden Tasks keine
  weitere Migration brauchen.

Nicht enthalten: neue Anweisung für die Erzählung, Auswahl der Ziele für den
Prompt, Ende erkennen, nächste Quest, Seite „Ziele“.

## Domain

- `GameConfiguration.quests_enabled: bool = True`.
- `GoalStatus` bekommt `ABANDONED = "abandoned"`.
- `Goal`: `related_entity_ids` heißt `owner_entity_ids`. Neu sind
  `started_at: StorySequence | None = None` (ohne Wert: aus der Eröffnung) und
  `ended_at: StorySequence | None = None`.
- Neue Invarianten, jede mit eigenem `InvariantCode`:
  - Jeder Besitzer ist eine Spielerfigur (`goal_owner_not_player`).
  - `ended_at` ist genau dann gesetzt, wenn das Ziel nicht offen ist, und liegt
    nicht vor `started_at` (`goal_period_invalid`).
  - Höchstens eine offene Hauptquest je `WorldState` (`goal_main_already_open`).

## Speicherung

- Eine Migration `027_main_quest.sql`:
  - `game_state_configurations.quests_enabled BOOLEAN NOT NULL DEFAULT TRUE`;
  - `world_goals`: Status `abandoned` erlaubt, `started_at` und `ended_at` als
    `INTEGER`, leer oder mindestens 1;
  - neue Tabelle `world_goal_owners`, aufgebaut wie
    `world_goal_related_entities`; die alte Tabelle entfällt. Kein Code legt
    bisher Ziele an, es wird nichts übernommen.
- „Ab hier neu erzählen“ behält den Schalter, wie die übrige Konfiguration.

## Eröffnung

- `ProposedMainQuest(title, description)` in
  `application/initialization_models.py`: beide Texte getrimmt und nicht leer.
- `StoryInitializationRequest.main_quest_wanted: bool = False`. Nur wenn `True`,
  verlangt das Antwortschema zusätzlich `main_quest` (Objekt mit `title` und
  `description` oder `null`). Sonst bleiben Schema und Prompt wie heute.
- Fehlt `main_quest` oder ist ein Text darin leer, ist das Ergebnis `None` und
  die Eröffnung gilt.
- Neue Prompt-Aufgabe `main_quest_opening` im Paket, die dreizehnte. Mit
  eingeschalteten Quests steht ihr Text zusätzlich in den Systemanweisungen der
  Eröffnung. Wortlaut:

  > Diese Geschichte hat eine Hauptquest: das große Vorhaben der Spielerfigur
  > oder, wenn mehrere Figuren gespielt werden, ihr gemeinsames. Leite sie aus
  > dem Initialprompt, den erzählerischen Vorgaben und deiner Eröffnung ab und
  > gib sie in main_quest zurück.
  >
  > title nennt das Vorhaben in höchstens acht Wörtern, etwa „Den verschwundenen
  > Bruder finden“. description sagt in ein bis zwei Sätzen, was erreicht werden
  > soll und woran man erkennt, dass es geschafft ist.
  >
  > Die Quest trägt über viele Abschnitte. Sie ist nicht der nächste Schritt und
  > schreibt keinen Weg vor. Auch eine ruhige Geschichte hat eine; formuliere
  > sie dann offen, etwa „Ihr Vertrauen gewinnen“. Verrate darin nichts, was die
  > Spielerfigur noch nicht wissen kann. Erwähne die Quest in der Erzählung
  > nicht als Aufgabe.

## Vorschlag und Bestätigung

- `GeneratedStoryOpening`, `InitializedStory`, `CachedGameRunProposal` und
  `GameRunProposal` tragen `main_quest: ProposedMainQuest | None = None`.
- `ConfirmGameRunProposalRequest.main_quest: MainQuestEdit | None = None` mit
  `title: str | None` und `description: str | None`; `None` behält den Text.
- Das Bestätigen legt daraus ein offenes Haupt-`Goal` ohne `started_at` an. Es
  gehört allen als Spieler bestätigten Figuren, in beiden Steuerungsmodi.
- Ohne Quest im Vorschlag entsteht kein Ziel. Eine Änderung ohne Quest im
  Vorschlag und ein leerer Text werden abgelehnt wie andere ungültige Angaben.

## HTTP

| Modell | Feld |
|---|---|
| `ProposeRunRequestModel` | `quests_enabled: bool = true` |
| `RunProposalModel` | `main_quest: {title, description} \| null` |
| `ConfirmRunProposalRequestModel` | `main_quest: {title?, description?} \| null`, ohne Angabe bleibt der Text; `title` höchstens 120, `description` höchstens 1000 Zeichen |
| `GameConfigurationModel` | `quests_enabled: bool` |
| `UpdateConfigurationRequestModel` | `quests_enabled: bool \| null = null`, ohne Angabe bleibt der Wert |
| `GoalModel` | `owner_entity_ids` statt `related_entity_ids`; neu `started_at` und `ended_at` (`int \| null`); Status auch `abandoned` |

## Oberfläche

- **Wizard, Schritt „Stil“:** Schalter „Quests“ mit Erklärung, sichtbar ohne
  „Eigene Kombination“ zu öffnen. Vorgabe an.
- **Wizard, letzter Schritt:** nach dem Namen der Geschichte die Hauptquest mit
  zwei Eingabefeldern, Titel und Beschreibung. Mit leerem Feld lässt sich die
  Geschichte nicht starten, ein Hinweis sagt warum. Gesendet wird nur, was
  geändert wurde. Kam trotz eingeschalteter Quests keine, steht dort ein
  Hinweis; ohne Quests steht dort nichts.
- **Einstellungen im Spiel:** derselbe Schalter, gespeichert mit „Übernehmen“.
- **Feld neben der Geschichte:** nur die offene Hauptquest. Ohne Quests sind das
  Feld und der Eintrag „Ziele“ in der Navigation ausgeblendet.
- Der Schalter ist ein gemeinsamer Baustein in `components/`.
