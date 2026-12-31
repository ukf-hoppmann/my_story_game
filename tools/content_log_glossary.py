"""German explanations for the log viewer (hover texts and the rule detail panel).

One place for all texts. The tool does not import the backend; a tools test
checks that ``RULE_HELP`` covers every ``story_game.domain.InvariantCode``.
"""

from __future__ import annotations

RULE_HELP = {
    "unclassified": "Allgemeine Regelverletzung ohne eigenen Code.",
    "duplicate_id": "Die ID gibt es schon; jede Entität, Beziehung und jeder Fakt braucht eine eigene.",
    "entity_alias_duplicate": "Ein Alias gehört schon zu einer anderen Entität.",
    "entity_actor_kind": "Eine Entität dieser Art kann kein Akteur sein.",
    "entity_kind_change": "Die Art einer bestehenden Entität darf sich nicht ändern.",
    "entity_label_change": "Ein Zug gibt nur einer Figur einmal ihren Namen; die alte Bezeichnung bleibt als Alias.",
    "entity_profile_kind": "Einen Steckbrief hat nur eine Person.",
    "entity_profile_change": "Eine ausgefüllte Angabe im Steckbrief ändert nur der Nutzer, nie ein Zug.",
    "profile_field_too_long": "Eine Angabe im Steckbrief ist zu lang.",
    "entity_unknown": "Der Verweis zeigt auf eine Entität, die es weder im Spielstand noch im Vorschlag gibt.",
    "link_unknown_entity": "Die Beziehung verweist auf eine unbekannte Entität.",
    "link_self_reference": "Eine Beziehung darf nicht von einer Entität auf sich selbst zeigen.",
    "link_quantity_not_positive": "Eine Menge an einer Beziehung muss größer als null sein.",
    "link_quantity_kind": "Diese Beziehungsart kennt keine Menge, es wurde aber eine angegeben.",
    "located_in_target_not_location": "„befindet sich in“ muss auf einen Ort zeigen.",
    "located_in_duplicate": "Die Entität befindet sich schon an einem Ort; es gibt nur einen.",
    "possesses_source_not_actor": "Nur Akteure (z. B. Personen) können etwas besitzen.",
    "possesses_target_not_item": "Besitzen geht nur auf Gegenstände.",
    "possesses_duplicate_owner": "Der Gegenstand hat schon einen Besitzer.",
    "contains_location_in_item": "Ein Gegenstand kann keinen Ort enthalten.",
    "member_of_target_not_faction": "„Mitglied von“ muss auf eine Gruppe zeigen.",
    "knows_requires_actors": "„kennt“ verbindet nur Akteure miteinander.",
    "fact_unknown_subject": "Der Fakt bezieht sich auf eine unbekannte Entität.",
    "fact_unknown": "Der Verweis zeigt auf einen Fakt, den es nicht gibt.",
    "knowledge_actor_invalid": "Nur Akteure können etwas wissen.",
    "knowledge_unknown_fact": "Das Wissen verweist auf einen unbekannten Fakt.",
    "knowledge_duplicate": "Der Akteur kennt diesen Fakt bereits.",
    "knowledge_time_order": "Die Zeitangaben des Wissens sind widersprüchlich (Ende vor Beginn).",
    "knowledge_not_known": "Die Figur kennt diesen Fakt nicht oder hat ihn schon vergessen.",
    "goal_unknown_entity": "Das Ziel verweist auf eine unbekannte Entität.",
    "goal_owner_not_player": "Ein Ziel kann nur Spielerfiguren gehören.",
    "goal_period_invalid": "Beginn und Ende des Ziels passen nicht zu seinem Status.",
    "goal_main_already_open": "Es ist schon eine Hauptquest offen.",
    "goal_end_without_quote": "Ende der Hauptquest ohne Belegstelle: das Modell nennt keinen Satz, der es zeigt; die Quest bleibt offen.",
    "goal_stages_invalid": "Die Etappen sind so nicht möglich (ein bis drei, mit Text und Anzahl von 1 bis 5), oder ein Eintrag hat keinen Namen.",
    "goal_completion_invalid": "Genau eine erledigte Quest hat alle Etappen voll; eine Antwort, die erfüllt und scheitern lässt, verliert das Scheitern.",
    "goal_stage_unknown": "Gezähltes für eine Etappe, die die Quest nicht hat.",
    "goal_stage_full": "Die Etappe ist schon voll; mehr zählt nicht.",
    "goal_entry_duplicate": "Schon gezählt: derselbe Name in dieser Etappe, oder im selben Zug ein zweiter Eintrag für sie.",
    "goal_entry_without_quote": "Gezähltes ohne Belegstelle: das Modell nennt keinen Satz, der es zeigt.",
    "goal_reference_duplicate": "Das Ziel wird mehrfach auf dieselbe Entität bezogen.",
    "goal_unknown": "Der Verweis zeigt auf ein Ziel, das es nicht gibt.",
    "link_unknown": "Der Verweis zeigt auf eine Beziehung, die es nicht gibt (z. B. beim Entfernen).",
    "scene_duplicate": "Die Szene wurde mehrfach gesetzt.",
    "scene_unknown_entity": "Die Szene nennt eine unbekannte Entität.",
    "scene_not_location": "Der Schauplatz der Szene muss ein Ort sein.",
    "already_inactive": "Der Eintrag ist schon nicht mehr aktiv und kann nicht noch einmal stillgelegt werden.",
    "not_inactive": "Der Eintrag ist noch aktiv und kann deshalb nicht wieder aktiviert werden.",
    "inactive_referenced": "Der Eintrag bezieht sich auf etwas, das nicht mehr aktiv ist.",
    "deactivate_not_allowed": "Ein Zug darf nur Gegenstände als verbraucht oder zerstört (nicht mehr aktiv) melden.",
    "momentary_fact": "Momentaner Fakt: gilt nur für den Augenblick und wird nicht gespeichert.",
    "scene_location_inactive": "Ein Schauplatz der Szene ist oder wäre nicht mehr aktiv; ein Schauplatz muss aktiv bleiben.",
}

CAUSE_HELP = {
    "invariant": "Regelverstoß: der Eintrag verletzt eine Regel der Domäne.",
    "unknown_reference": "Unbekannter Verweis: der Eintrag nennt etwas, das sich nicht auflösen lässt.",
    "dependency": "Abhängigkeit: der Eintrag hing an einem verworfenen Eintrag (z. B. einer verworfenen neuen Entität).",
    "pair": "Paar: eine Hälfte eines Ortswechsels oder einer Weitergabe/Ablage eines Gegenstands fiel, deshalb auch diese.",
    "conflict": "Widerspruch: der Eintrag widerspricht einem anderen Eintrag desselben Vorschlags; beide fallen.",
    "duplicate_name": "Gleicher Name: die neue Entität gibt es schon; sie wird nicht angelegt, Verweise zeigen auf die vorhandene.",
    "same_as": "Vom Modell als vorhanden markiert: die neue Entität gibt es schon; sie wird nicht angelegt, Verweise zeigen auf die vorhandene.",
    "not_a_thing": "Kein eigenständiger Gegenstand: das Modell ordnet ihn selbst als Teil von etwas, Wirkung, Geste oder Kulisse ein; er wird nicht angelegt.",
    "body_part": "Körperteil: der neue Gegenstand ist nur ein Körperteil oder eine Geste einer Figur und wird nicht angelegt.",
    "still_in_use": "Noch benutzt: der Vorschlag legt den Gegenstand still und speichert zugleich etwas über ihn (Änderung oder Beziehung); er bleibt aktiv.",
    "location_without_successor": "Verbleib ohne Nachfolger: eine Figur, eine Kreatur oder ein Gegenstand verliert Ort, Besitzer oder Behälter nur zusammen mit einem neuen.",
    "duplicate": "Gleiches: diesen Fakt oder diese Beziehung gibt es schon; er wird nicht noch einmal gespeichert.",
    "superseded": "Überstimmt: ein Gegenstand hat nur einen Verbleib; ein anderer Besitzer oder Ort desselben Vorschlags geht vor.",
    "only_mentioned": "Nur erwähnt: der neue Gegenstand hat keinen Verbleib und kommt nur in wörtlicher Rede vor; er wird nicht angelegt.",
    "returned": "Zurückgekehrt: ein gleichnamiger Gegenstand lag noch am Schauplatz oder wurde aufgeräumt und gehörte jemandem dort; er wird wieder aktiv, Verweise zeigen auf ihn.",
    "over_limit": "Über der Obergrenze: je Durchgang verschwinden nur wenige Einträge; der Rest bleibt bis zum nächsten Mal.",
}
CAUSE_LABELS = {
    "invariant": "Regelverstoß", "unknown_reference": "Unbekannter Verweis",
    "dependency": "Abhängigkeit", "pair": "Paar (Ortswechsel, Gegenstand)", "conflict": "Widerspruch",
    "duplicate_name": "Gleicher Name (umgeleitet)",
    "same_as": "Laut Modell vorhanden (umgeleitet)",
    "not_a_thing": "Kein eigenständiger Gegenstand",
    "body_part": "Körperteil oder Geste",
    "still_in_use": "Noch benutzt",
    "location_without_successor": "Ort ohne Nachfolger",
    "duplicate": "Gilt schon",
    "superseded": "Überstimmter Verbleib",
    "only_mentioned": "Nur in Rede genannt",
    "returned": "Zurückgekehrt (umgeleitet)",
    "over_limit": "Über der Obergrenze",
}
AREA_LABELS = {
    "added_links": "Beziehungen", "new_entities": "Neue Dinge", "added_facts": "Fakten",
    "scene": "Szene", "knowledge": "Wissen", "forgotten_knowledge": "Vergessenes Wissen", "removed_links": "Entfernte Beziehungen",
    "entity_updates": "Änderungen an Dingen", "removed_facts": "Entfernte Fakten",
    "deactivated_entities": "Stillgelegte Dinge",
    "main_quest_end": "Ende der Hauptquest",
    "main_quest_progress": "Gezähltes der Hauptquest",
    "obsolete": "Aufräumen",
}
STATUS_HELP = {
    "done": "Der Zug wurde fertig erzählt und gespeichert.",
    "failed": "Der Versuch ist gescheitert (Fehler, Zeitüberschreitung oder Token-Limit eines Modellaufrufs).",
    "running": "Der Versuch läuft noch, oder es wurde noch kein Ende geloggt.",
    "interrupted": "Der Versuch endete ohne Fehler und ohne Abschluss, vermutlich Abbruch oder Neustart.",
    "unknown": "Kein Zug (z. B. Spielstart, Szenenbild).",
}
KPI_HELP = {
    "avg_duration": "Mittlere Dauer eines fertigen Zugversuchs, vom Kontext bis zum letzten Eintrag.",
    "extraction_share": "Anteil der Extraktion an der Gesamtdauer der fertigen Versuche.",
    "approved": "Übernommene Änderungen aus Versuchen, bei denen die Zahl geloggt wurde (nur wenn etwas verworfen wurde).",
    "dropped": "Einzeln verworfene Einträge aller Versuche.",
}
COLUMN_HELP = {
    "turn": "Kurzform der Eingabe-ID und die Nummer des Versuchs.",
    "state": "Stand des Versuchs.",
    "total": "Dauer vom ersten bis zum letzten Eintrag des Versuchs.",
    "story": "Dauer des Modellaufrufs „Story erzeugen“.",
    "extraction": "Dauer des Modellaufrufs „Extraktion“ (Änderungen an der Welt herausziehen).",
    "thinking": "Denk-Tokens (reasoning_tokens) aller Modellaufrufe des Versuchs.",
    "approved": "Übernommene Änderungen. „alle“: nichts verworfen, die Zahl wird nicht geloggt.",
    "dropped": "Einzeln verworfene Einträge; Klick zeigt sie im Reiter „Verworfen“.",
    "tokens": "Prompt-Tokens → Antwort-Tokens (davon Denken).",
    "thinking_share": "Anteil der Denk-Tokens an den Antwort-Tokens.",
}
PART_HELP = {
    "system": "System-Prompt: Anweisungen an das Modell.",
    "user": "User-Prompt: die eigentliche Anfrage mit Kontext.",
    "reasoning": "Denken: der Gedankengang des Modells (reasoning).",
    "answer": "Antwort: die rohe Antwort des Modells.",
    "result": "Ergebnis: was das Programm daraus gemacht hat.",
}


def rule_help(code: str) -> str:
    if not code:
        return "Kein Regelcode: Folgeverwurf (hing an einem anderen Eintrag)."
    return RULE_HELP.get(code, "Unbekannter Regelcode (nicht in der Erklärungsliste).")
