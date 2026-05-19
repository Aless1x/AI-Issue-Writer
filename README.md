# AI Issue Writer

A GitHub Actions workflow that automatically fills in issues using AI when a specific label is applied.

## How It Works

1. An issue is created and labeled with the trigger label (e.g. `ai-process`)
2. The workflow reads the issue title and existing description
3. The AI (LLM) generates content based on:
   - The issue title and description
   - Project context from the config
   - `AGENTS.md` (if present in repo root)
   - All other issues in the project (titles only)
4. The AI fills in the configured project fields and updates the issue description

## Setup

### 1. Prepare Your GitHub Project

Create a GitHub Project and define the fields you want the AI to fill (e.g. Epic, Category, Priority, Target Release).

**Important:** For User-level Projects (`github.com/users/<name>/projects/<number>`), the `GITHUB_TOKEN` does **NOT** have GraphQL read access. You must manually enter Field IDs and Option IDs in the config.

### 2. Find Field IDs and Option IDs

#### Finding Field IDs

1. Open your GitHub Project in the browser (e.g. `https://github.com/users/Aless1x/projects/3`)
2. Open DevTools (`F12` or `Cmd+Option+I` on Mac)
3. Go to the **Network** tab
4. Filter by `graphql` in the filter box
5. Click on any field value in your project table to change it (e.g. change a status)
6. Look for the GraphQL request in the Network tab (it will be a `POST` to `graphql`)
7. Click on the request and go to the **Payload** tab
8. Look for the `updateProjectV2ItemFieldValue` mutation
9. Find the `fieldId` value — it looks like: `PVTSSF_lADOxxxxxxxx`
10. Repeat for each field you want to use

#### Finding Option IDs (for single_select fields)

In the same GraphQL request payload:
1. Look at the `value` section of the mutation
2. For single_select fields, you'll see an `optionId` field
3. The option ID looks like: `PVTSSO_lADOxxxxxxxx`
4. Repeat for each option you want to use

**Example of what to look for in the payload:**
```json
{
  "query": "mutation updateProjectV2ItemFieldValue...",
  "variables": {
    "input": {
      "projectId": "PVT_xxx",
      "itemId": "PVTI_xxx",
      "fieldId": "PVTSSF_lADOxxxxxxxx",
      "value": {
        "singleSelectOptionId": "PVTSSO_lADOxxxxxxxx"
      }
    }
  }
}
```

### 3. Configure the Project

Edit `.ai-issue-config.yml` in your repository root:

```yaml
llm:
  api_url: "https://your-llm-endpoint/v1"
  model: "your-model-name"

trigger_label: "ai-process"

project_context: |
  Describe your project here. Include architecture, tech stack,
  coding conventions, and any other relevant context that helps
  the LLM understand and categorize issues correctly.

# Only the project number from the URL
project_id: "3"

# Field IDs from your GitHub Project (required for User-level Projects)
# Replace the placeholder values with your actual field IDs!
field_ids:
  Epic: "PVTSSF_lADOxxxxxxxx"
  Category: "PVTSSF_lADOxxxxxxxx"
  Priority: "PVTSSF_lADOxxxxxxxx"
  Target Release: "PVTSSF_lADOxxxxxxxx"

# Field types and options for single_select fields
# Use "text" for plain text fields
# For single_select, provide the option IDs
field_types:
  Epic: "text"
  Category:
    type: "single_select"
    options:
      "Frontend": "PVTSSO_lADOxxxxxxxx"
      "Backend": "PVTSSO_lADOxxxxxxxx"
  Priority:
    type: "single_select"
    options:
      "Low": "PVTSSO_lADOxxxxxxxx"
      "Medium": "PVTSSO_lADOxxxxxxxx"
      "High": "PVTSSO_lADOxxxxxxxx"
  Target Release: "text"

# Fields the AI should fill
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

### 4. Add LLM API Key as a Secret

Go to `Settings → Secrets and variables → Actions` and add:
- `LLM_API_KEY` – Your API key for the LLM endpoint

### 5. AGENTS.md (Optional)

Create an `AGENTS.md` file in your repository root. It will be automatically read and provides the AI with additional context about coding conventions, architecture decisions, etc.

## Testing the Workflow

1. Create an issue with a title and optional description
2. Add the label `ai-process`
3. The workflow will automatically start and fill in the issue

### Dry Run

Set `dry_run: true` in the config to see the AI output without making any changes.

## Repository-Project vs User-Project

| | Repository-Project | User-Project |
|---|---|---|
| URL | `github.com/<owner>/<repo>/projects/<n>` | `github.com/users/<name>/projects/<n>` |
| GraphQL Access | Works with `GITHUB_TOKEN` | **NOT** available with `GITHUB_TOKEN` |
| Config | `field_ids` not required | `field_ids` **required** |

For a Repository-Project, you can remove `field_ids` and `field_types` from the config — the fields will be automatically fetched via GraphQL.

## Troubleshooting

### GraphQL Error: "Could not resolve to a ProjectV2 with the number X"

This happens when using a User-level Project with `GITHUB_TOKEN`. The token doesn't have access to user projects via GraphQL.

**Solution:** Enter the `field_ids` and `field_types` manually in the config (see step 2 above).

### GraphQL Error: "Resource not accessible by integration"

Same issue — `GITHUB_TOKEN` doesn't have permission for User-level Projects.

**Solution:** Use `field_ids` in the config instead of relying on GraphQL fetches.

### Why not use a Personal Access Token (PAT)?

Using a PAT would work, but:
- PATs give broad access to your account
- Not suitable for team projects or organizations
- Field IDs are safe to commit — they only reference specific fields in your project
- No security risk with `field_ids` in the config
