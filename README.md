# AI Issue Writer

Ein GitHub Actions Workflow, der Issues automatisch anhand eines Labels mit AI befüllt.

## Funktionsweise

1. Ein Issue wird mit dem Trigger-Label (z.B. `ai-process`) markiert
2. Der Workflow liest den Issue-Titel und die bestehende Beschreibung
3. Die AI (LLM) generiert basierend auf:
   - Dem Issue-Titel und der Beschreibung
   - Dem Projekt-Kontext aus der Config
   - Der `AGENTS.md` (falls vorhanden)
   - Allen anderen Issues im Projekt (nur Titel)
4. Die AI befüllt die konfigurierten Project-Felder und die Issue-Beschreibung

## Setup

### 1. GitHub Project vorbereiten

Erstelle ein GitHub Project und definiere die Felder die die AI befüllen soll (z.B. Epic, Category, Priority, Target Release).

**Wichtig:** Bei User-level Projects (`github.com/users/<name>/projects/<number>`) hat der `GITHUB_TOKEN` keinen GraphQL-Lesezugriff auf das Project. Du musst daher die Field-IDs und Option-IDs manuell in die Config eintragen.

### 2. Field-IDs und Option-IDs ermitteln

1. Öffne dein GitHub Project im Browser
2. Öffne die DevTools (F12) → Network Tab → filtere nach `graphql`
3. Klicke auf ein beliebiges Feld im Project um einen GraphQL-Request auszulösen
4. Im Request-Payload findest du die `fieldId` (z.B. `PVTSSF_lADOxxxxxx`)
5. Für single_select-Felder: Klicke auf eine Option und finde die `optionId` (z.B. `PVTSSO_lADOxxxxxx`)

### 3. Config anpassen

Bearbeite `.ai-issue-config.yml` im Repository-Root:

```yaml
llm:
  api_url: "https://deine-llm-endpoint/v1"
  model: "dein-modell-name"

trigger_label: "ai-process"

project_context: |
  Beschreibe dein Projekt hier...

# Nur die Project-Number aus der URL
project_id: "3"

# Field-IDs aus dem Project (siehe Schritt 2)
field_ids:
  Epic: "PVTSSF_lADOxxxxxx"
  Category: "PVTSSF_lADOxxxxxx"
  Priority: "PVTSSF_lADOxxxxxx"
  Target Release: "PVTSSF_lADOxxxxxx"

# Field-Typen und Options für single_select-Felder
field_types:
  Epic: "text"
  Category:
    type: "single_select"
    options:
      "Frontend": "PVTSSO_lADOxxxxxx"
      "Backend": "PVTSSO_lADOxxxxxx"
  Priority:
    type: "single_select"
    options:
      "Low": "PVTSSO_lADOxxxxxx"
      "Medium": "PVTSSO_lADOxxxxxx"
      "High": "PVTSSO_lADOxxxxxx"
  Target Release: "text"

# Felder die die AI befüllen soll
fields:
  - "Epic"
  - "Category"
  - "Priority"
  - "Target Release"

description_template: |
  ## Overview
  {{overview}}

  ## Acceptance Criteria
  {{criteria}}

  ## Technical Notes
  {{notes}}

remove_trigger_label: true
dry_run: false
```

### 4. LLM API Key als Secret hinterlegen

Gehe zu `Settings → Secrets and variables → Actions` und füge hinzu:
- `LLM_API_KEY` – Dein API-Key für die LLM-Endpunkt

### 5. AGENTS.md (optional)

Erstelle eine `AGENTS.md` im Repository-Root. Diese wird automatisch eingelesen und gibt der AI zusätzlichen Kontext über Coding-Konventionen, Architektur-Entscheidungen etc.

## Workflow testen

1. Erstelle ein Issue mit Titel und optional einer kurzen Beschreibung
2. Füge das Label `ai-process` hinzu
3. Der Workflow startet automatisch und befüllt das Issue

### Dry Run

Setze `dry_run: true` in der Config um die AI-Ausgabe zu sehen ohne Änderungen vorzunehmen.

## Repository-Project vs User-Project

| | Repository-Project | User-Project |
|---|---|---|
| URL | `github.com/<owner>/<repo>/projects/<n>` | `github.com/users/<name>/projects/<n>` |
| GraphQL Zugriff | Funktioniert mit `GITHUB_TOKEN` | **Nicht** mit `GITHUB_TOKEN` |
| Config | `field_ids` nicht nötig | `field_ids` **erforderlich** |

Bei einem Repository-Project kannst du `field_ids` und `field_types` aus der Config entfernen – die Felder werden dann automatisch per GraphQL ausgelesen.
