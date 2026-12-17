# TASK-041 — Szenenbild live gegen Modal verifizieren

## State

- Goal/Status: Kriterien an die neue Bildsteuerung angepasst; wartet auf die Umsetzung von `NEW-bild-steuerung` und die Kostenfreigabe.
- Next step: Nach der Umsetzung der Story ausführen, nur mit ausdrücklicher Freigabe des Owners.
- Open: Keine.
- Decided:
  - Kriterien auf Katalogimport, Einstellung, LoRA-Bild, TAGS/SENTENCES, Anweisungen, Fehlerfall und Tagesbericht umgestellt; die Modellliste von Modal gibt es nicht mehr (2026-12-17)
  - Abhängigkeiten unverändert; der Test läuft nach der Story (2026-12-17)
- References: Story NEW-bild-steuerung (Notes und Spec)

State confirmed after entry 2026-12-17 — Kriterien angepasst (3ad148fd9892)

## 2026-12-17 — Kriterien angepasst

### Discussed

- Das alte Kriterium „Capabilities mit echter Modellliste“ entfällt, weil die Modellliste aus dem Katalog kommt und Modal nicht mehr danach gefragt wird.

### Decided

- Kriterien neu gefasst (Owner: „passe sie an“, 2026-12-17). Das Ziel bleibt (Ende-zu-Ende-Livetest mit Kostenfreigabe).

### Open

- Keine.
