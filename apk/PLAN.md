# Umsetzungsplan: Android-App mit eigener Oberfläche

Freigegeben vom Owner am 2027-01-01. Was gebaut wird, steht in den Specs der
Aufgaben unter `docs/todo/items/`; hier stehen Reihenfolge, Zuschnitt und
Arbeitsweise. Der Plan wird mit `NEW-app-integration` entfernt.

## Abschnitte

Jede Aufgabe ist eine eigene Sitzung mit eigenem Branch.

| # | Aufgabe | Branch | Beginnt nach | Ändert | Prüfung |
|---|---|---|---|---|---|
| 1 | `NEW-app-anmeldung-backend` | `claude/app-anmeldung-backend` | sofort | `Backend/` | Test zuerst; Backend-Tests, mypy |
| 2 | `NEW-app-gemeinsamer-code` | `claude/app-gemeinsamer-code` | sofort, neben 1 | `Frontend-Web/` | Umbau: bestehende Tests, Typen, Lint, Build |
| 3 | `NEW-app-geruest` | `claude/app-geruest` | 1 und 2 | `apk/`, CI | Tests der App, Debug-APK, alte Hülle baut |
| 4 | `NEW-app-fingerabdruck` | `claude/app-fingerabdruck` | 3 | `apk/` | Tests, JUnit, **Owner prüft am Gerät** |
| 5 | `NEW-app-spielen` | `claude/app-spielen` | 4 samt Prüfung | `apk/` | Tests, Bilder in Handygröße |
| 6 | `NEW-app-neues-spiel` | `claude/app-neues-spiel` | 5 | `apk/` | wie 5 |
| 7 | `NEW-app-welt` | `claude/app-welt` | 5, neben 6 | `apk/` | wie 5 |
| 8 | `NEW-app-ziele-chronik-stil` | `claude/app-ziele-chronik-stil` | 5, neben 6 | `apk/` | wie 5 |
| 9 | `NEW-app-tablet` | `claude/app-tablet` | 6, 7, 8 | `apk/` | Bilder in sechs Breiten |
| 10 | `NEW-app-integration` | `claude/app-integration` | 9 | `apk/`, `tools/`, Doku | ganzer Ablauf, signierte APK, Prüfliste |

Vorgezogen aus 10 (Wunsch des Owners, 2027-01-02): Starter auf die neue App umstellen und
die alte Hülle entfernen, Branch `claude/app-starter`, direkt nach 4.

Kein Halt nach 4 (Owner, 2027-01-02): 5 bis 10 werden ohne Unterbrechung gebaut, der Owner
prüft am Ende alles auf einmal am Gerät. Ursprünglich galt:

Der Halt nach 4 braucht das neue Backend online, also vorher einen Merge nach
`main` mit Freigabe des Owners.

Schnittstellen zwischen den Abschnitten stehen fest: Vertrag der Anmeldung
(Spec 1), `configureApi`, `redeemAppLogin` und die Hooks in `features/` (Spec 2),
`SessionVault` (Spec 3). Ändert eine Aufgabe sie, hält sie an und meldet es.

## Arbeitsweise einer Sitzung

1. Lesen: `CLAUDE.md`, `docs/development/architecture.md` mit den passenden Scopes,
   Spec der Aufgabe und von `NEW-android-apk`, den Entwurf in `apk/design/`.
2. Nur die eigene Aufgabe umsetzen, in kleinen Commits auf dem eigenen Branch. Neue
   Bausteine vorher in den Katalogen suchen.
3. Ist etwas unklar oder passt eine Regel nicht: anhalten und der planenden Sitzung
   melden, nicht raten.
4. Notizen nur in der eigenen Aufgabe (`docs/todo/items/<ID>/`). `TODO.md`, Tagesbericht,
   Mindmap, `docs/VERSION` und `PLAN.md` ändert nur die planende Sitzung.
5. Am Ende: alle Prüfungen des Abschnitts, pushen, Ergebnis melden: was fertig ist, was
   geprüft wurde und was nicht.

Die planende Sitzung prüft jedes Ergebnis gegen Spec und Kriterien, lässt Mängel
nachbessern, führt den Branch in `claude/adoring-mayer-697fsw` zusammen und startet die
nächste Aufgabe. Nach `main` geht nur etwas mit Freigabe des Owners; erst dort wird eine
Version vergeben.

## Dimensionen

Persistenz §1, §4 · Zustand §2, §5 · Schnittstellen §1, §2 · Oberfläche §3 bis §9 ·
Konfiguration §1, §3 · Sicherheit §1, §3, §4 · Fehlerfälle je Abschnitt · Betrieb §10 ·
Tests und Doku je Abschnitt; nicht berührt: Spiellogik, Prompts, Modelle.
