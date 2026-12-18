# TASK-041 — Szenenbild live gegen Modal verifizieren

## State

- Goal/Status: Kriterien an die neue Bildsteuerung angepasst; die Umsetzung von `NEW-bild-steuerung` ist bis auf Lebenszyklus und LoRA-LLM fertig; wartet auf die Kostenfreigabe (2026-12-18).
- Next step: Mit ausdrücklicher Freigabe des Owners gegen Modal ausführen.
- Open: Keine.
- Decided:
  - Kriterien auf Katalogimport, Einstellung, LoRA-Bild, TAGS/SENTENCES, Anweisungen, Fehlerfall und Tagesbericht umgestellt; die Modellliste von Modal gibt es nicht mehr (2026-12-17)
  - Abhängigkeiten unverändert; der Test läuft nach der Story (2026-12-17)
- References: Story NEW-bild-steuerung (Notes und Spec)

State confirmed after entry 2026-12-18 — Stand nach der Bildsteuerung (f25ab368ab3b)

## 2026-12-17 — Kriterien angepasst

### Discussed

- Das alte Kriterium „Capabilities mit echter Modellliste“ entfällt, weil die Modellliste aus dem Katalog kommt und Modal nicht mehr danach gefragt wird.

### Decided

- Kriterien neu gefasst (Owner: „passe sie an“, 2026-12-17). Das Ziel bleibt (Ende-zu-Ende-Livetest mit Kostenfreigabe).

### Open

- Keine.

## 2026-12-18 — Stand nach der Bildsteuerung

### Discussed

- Kopf nannte die Bildsteuerung noch als nicht umgesetzt; sie ist im Code vorhanden (Katalogimport, Einstellung, Plan, Frontend).

### Decided

- Nächster Schritt auf die Kostenfreigabe verkürzt.
