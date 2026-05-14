#!/usr/bin/env python3
"""
AI Issue Writer - GitHub Workflow Tool

Reads an issue, uses LLM to fill in project fields and update description,
then updates the GitHub Project item accordingly.
"""

import json
import os
import re
import sys
from pathlib import Path

import requests
import yaml


class Config:
    """Loads and validates configuration from .ai-issue-config.yml"""

    def __init__(self, config_path=None):
        if config_path is None:
            config_path = Path(__file__).parent.parent.parent / ".ai-issue-config.yml"
        self.config_path = Path(config_path)
        self.data = self._load()

    def _load(self):
        if not self.config_path.exists():
            print(f"ERROR: Config file not found: {self.config_path}")
            sys.exit(1)
        with open(self.config_path, "r") as f:
            return yaml.safe_load(f)

    @property
    def llm_api_url(self):
        return self.data["llm"]["api_url"].rstrip("/")

    @property
    def llm_model(self):
        return self.data["llm"]["model"]

    @property
    def trigger_label(self):
        return self.data.get("trigger_label", "ai-process")

    @property
    def project_context(self):
        return self.data.get("project_context", "")

    @property
    def project_id(self):
        return self.data.get("project_id")

    @property
    def fields(self):
        raw = self.data.get("fields", [])
        result = []
        for item in raw:
            if isinstance(item, str):
                result.append({"name": item, "allowed_options": None})
            elif isinstance(item, dict):
                result.append({
                    "name": item["name"],
                    "allowed_options": item.get("allowed_options"),
                })
        return result

    @property
    def field_ids(self):
        return self.data.get("field_ids")

    @property
    def field_types(self):
        raw = self.data.get("field_types", {})
        result = {}
        for name, info in raw.items():
            if isinstance(info, str):
                result[name] = {"type": info, "options": None}
            elif isinstance(info, dict):
                result[name] = {
                    "type": info["type"],
                    "options": info.get("options"),
                }
        return result

    @property
    def field_ids(self):
        return self.data.get("field_ids")

    @property
    def field_types(self):
        raw = self.data.get("field_types", {})
        result = {}
        for name, info in raw.items():
            if isinstance(info, str):
                result[name] = {"type": info, "options": None}
            elif isinstance(info, dict):
                result[name] = {
                    "type": info["type"],
                    "options": info.get("options"),
                }
        return result

    @property
    def field_ids(self):
        return self.data.get("field_ids")

    @property
    def field_types(self):
        raw = self.data.get("field_types", {})
        result = {}
        for name, info in raw.items():
            if isinstance(info, str):
                result[name] = {"type": info, "options": None}
            elif isinstance(info, dict):
                result[name] = {
                    "type": info["type"],
                    "options": info.get("options"),
                }
        return result

    @property
    def description_template(self):
        return self.data.get("description_template", "")

    @property
    def target_status(self):
        return self.data.get("target_status", "Ready")

    @property
    def remove_trigger_label(self):
        return self.data.get("remove_trigger_label", True)

    @property
    def dry_run(self):
        return self.data.get("dry_run", False)


class GitHubClient:
    """Handles all GitHub API interactions (REST + GraphQL)"""

    def __init__(self, token, owner, repo):
        self.token = token
        self.owner = owner
        self.repo = repo
        self.rest_base = f"https://api.github.com/repos/{owner}/{repo}"
        self.graphql_url = "https://api.github.com/graphql"
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        self.graphql_headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        self._owner_type = None

    def _get_owner_type(self):
        if self._owner_type is None:
            resp = requests.get(f"https://api.github.com/users/{self.owner}", headers=self.headers)
            resp.raise_for_status()
            data = resp.json()
            self._owner_type = "organization" if data.get("type") == "Organization" else "user"
        return self._owner_type

    def _build_query(self, query_template):
        owner_type = self._get_owner_type()
        return query_template.replace("$ownerType(login: $owner)", f"{owner_type}(login: $owner)")

    def get_issue(self, issue_number):
        """Get issue details via REST API"""
        resp = requests.get(f"{self.rest_base}/issues/{issue_number}", headers=self.headers)
        resp.raise_for_status()
        return resp.json()

    def get_project_fields(self, project_id):
        """Get all custom fields from a GitHub Project via GraphQL"""
        query_template = """
        query($owner: String!, $projectNumber: Int!) {
            $ownerType(login: $owner) {
                projectV2(number: $projectNumber) {
                    id
                    fields(first: 100) {
                        nodes {
                            ... on ProjectV2FieldCommon {
                                id
                                name
                            }
                            ... on ProjectV2SingleSelectField {
                                id
                                name
                                options {
                                    id
                                    name
                                }
                            }
                        }
                    }
                }
            }
        }
        """
        query = self._build_query(query_template)
        project_number = self._extract_project_number(project_id)
        variables = {"owner": self.owner, "projectNumber": project_number}
        resp = requests.post(
            self.graphql_url,
            headers=self.graphql_headers,
            json={"query": query, "variables": variables},
        )
        resp.raise_for_status()
        data = resp.json()
        if "errors" in data:
            raise Exception(f"GraphQL error: {data['errors']}")
        project = data["data"][self._owner_type]["projectV2"]
        fields = []
        for node in project["fields"]["nodes"]:
            field = {"id": node["id"], "name": node["name"]}
            if "options" in node:
                field["type"] = "single_select"
                field["options"] = {opt["name"]: opt["id"] for opt in node["options"]}
            else:
                field["type"] = "text"
            fields.append(field)
        return fields

    def get_project_item_id(self, project_id, issue_node_id):
        """Get the project item ID for a given issue"""
        project_number = self._extract_project_number(project_id)
        query_template = """
        query($owner: String!, $projectNumber: Int!) {
            $ownerType(login: $owner) {
                projectV2(number: $projectNumber) {
                    items(first: 100) {
                        nodes {
                            id
                            content {
                                ... on Issue {
                                    id
                                    number
                                }
                            }
                        }
                    }
                }
            }
        }
        """
        query = self._build_query(query_template)
        variables = {"owner": self.owner, "projectNumber": project_number}
        resp = requests.post(
            self.graphql_url,
            headers=self.graphql_headers,
            json={"query": query, "variables": variables},
        )
        resp.raise_for_status()
        data = resp.json()
        if "errors" in data:
            raise Exception(f"GraphQL error: {data['errors']}")
        items = data["data"][self._owner_type]["projectV2"]["items"]["nodes"]
        for item in items:
            if item["content"] and item["content"]["id"] == issue_node_id:
                return item["id"]
        return None

    def add_issue_to_project(self, project_id, issue_node_id):
        """Add an issue to a GitHub Project"""
        mutation = """
        mutation($projectId: ID!, $contentId: ID!) {
            addProjectV2ItemById(input: {
                projectId: $projectId
                contentId: $contentId
            }) {
                item {
                    id
                }
            }
        }
        """
        variables = {"projectId": project_id, "contentId": issue_node_id}
        resp = requests.post(
            self.graphql_url,
            headers=self.graphql_headers,
            json={"query": mutation, "variables": variables},
        )
        resp.raise_for_status()
        data = resp.json()
        if "errors" in data:
            raise Exception(f"GraphQL error: {data['errors']}")
        return data["data"]["addProjectV2ItemById"]["item"]["id"]

    def get_all_project_issues(self, project_id):
        """Get all issue titles in the project"""
        project_number = self._extract_project_number(project_id)
        query_template = """
        query($owner: String!, $projectNumber: Int!) {
            $ownerType(login: $owner) {
                projectV2(number: $projectNumber) {
                    items(first: 100) {
                        nodes {
                            content {
                                ... on Issue {
                                    title
                                    number
                                }
                            }
                        }
                    }
                }
            }
        }
        """
        query = self._build_query(query_template)
        variables = {"owner": self.owner, "projectNumber": project_number}
        resp = requests.post(
            self.graphql_url,
            headers=self.graphql_headers,
            json={"query": query, "variables": variables},
        )
        resp.raise_for_status()
        data = resp.json()
        if "errors" in data:
            raise Exception(f"GraphQL error: {data['errors']}")
        items = data["data"][self._owner_type]["projectV2"]["items"]["nodes"]
        issues = []
        for item in items:
            content = item.get("content")
            if content and "title" in content:
                issues.append({"title": content["title"], "number": content["number"]})
        return issues

    def update_project_item_field(self, project_id, item_id, field_id, value):
        """Update a text field on a project item"""
        mutation = """
        mutation($projectId: ID!, $itemId: ID!, $fieldId: ID!, $value: String!) {
            updateProjectV2ItemFieldValue(input: {
                projectId: $projectId
                itemId: $itemId
                fieldId: $fieldId
                value: { text: $value }
            }) {
                projectV2Item {
                    id
                }
            }
        }
        """
        variables = {
            "projectId": project_id,
            "itemId": item_id,
            "fieldId": field_id,
            "value": value,
        }
        resp = requests.post(
            self.graphql_url,
            headers=self.graphql_headers,
            json={"query": mutation, "variables": variables},
        )
        resp.raise_for_status()
        data = resp.json()
        if "errors" in data:
            raise Exception(f"GraphQL error: {data['errors']}")
        return data

    def update_project_item_single_select(self, project_id, item_id, field_id, option_id):
        """Update a single select field on a project item"""
        mutation = """
        mutation($projectId: ID!, $itemId: ID!, $fieldId: ID!, $optionId: String!) {
            updateProjectV2ItemFieldValue(input: {
                projectId: $projectId
                itemId: $itemId
                fieldId: $fieldId
                value: { singleSelectOptionId: $optionId }
            }) {
                projectV2Item {
                    id
                }
            }
        }
        """
        variables = {
            "projectId": project_id,
            "itemId": item_id,
            "fieldId": field_id,
            "optionId": option_id,
        }
        resp = requests.post(
            self.graphql_url,
            headers=self.graphql_headers,
            json={"query": mutation, "variables": variables},
        )
        resp.raise_for_status()
        data = resp.json()
        if "errors" in data:
            raise Exception(f"GraphQL error: {data['errors']}")
        return data

    def update_issue_body(self, issue_number, body):
        """Update issue description via REST API"""
        resp = requests.patch(
            f"{self.rest_base}/issues/{issue_number}",
            headers=self.headers,
            json={"body": body},
        )
        resp.raise_for_status()
        return resp.json()

    def remove_label(self, issue_number, label):
        """Remove a label from an issue"""
        resp = requests.delete(
            f"{self.rest_base}/issues/{issue_number}/labels/{label}",
            headers=self.headers,
        )
        resp.raise_for_status()
        return resp.json()

    def _extract_project_number(self, project_id):
        """Extract project number from project ID string or use it directly as number"""
        if project_id.isdigit():
            return int(project_id)
        match = re.search(r'/projects/(\d+)', project_id)
        if match:
            return int(match.group(1))
        raise Exception(
            f"Invalid project_id: '{project_id}'. "
            "Use the project number from the URL (e.g. '5' or the full URL "
            "'https://github.com/users/<name>/projects/<number>')"
        )


class LLMClient:
    """Handles LLM API interactions"""

    def __init__(self, api_url, model, api_key):
        self.api_url = f"{api_url.rstrip('/')}/chat/completions"
        self.model = model
        self.api_key = api_key

    def call(self, prompt):
        """Call the LLM API and return the response"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are an AI assistant that helps categorize and structure GitHub issues. "
                        "You MUST return valid JSON only, no markdown, no explanation. "
                        "The JSON must have this exact structure:\n"
                        '{\n'
                        '  "fields": {\n'
                        '    "FieldName": "Value"\n'
                        '  },\n'
                        '  "description": "Filled description template"\n'
                        '}'
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.3,
            "max_tokens": 2000,
        }
        resp = requests.post(self.api_url, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()
        content = data["choices"][0]["message"]["content"]
        return self._parse_json(content)

    def _parse_json(self, content):
        """Extract and parse JSON from LLM response"""
        content = content.strip()
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
        content = content.strip()
        return json.loads(content)


def build_prompt(config, issue, project_issues, project_fields, agents_md_content=None):
    """Build the prompt for the LLM"""
    field_descriptions = []
    for field in project_fields:
        config_field = next((f for f in config.fields if f["name"] == field["name"]), None)
        if not config_field:
            continue
        allowed = config_field.get("allowed_options")
        if allowed:
            options_str = ", ".join(allowed)
        elif field.get("options"):
            options_str = ", ".join(field["options"].keys())
        else:
            options_str = "free text"
        field_descriptions.append(f"- {field['name']} ({field['type']}): {options_str}")

    issue_titles = "\n".join(
        [f"  - #{i['number']}: {i['title']}" for i in project_issues]
    )

    agents_md_section = ""
    if agents_md_content:
        agents_md_section = f"""AGENTS.MD CONTEXT:
{agents_md_content}

"""

    prompt = f"""You are helping to structure a GitHub issue.

PROJECT CONTEXT:
{config.project_context}

{agents_md_section}EXISTING ISSUES IN PROJECT:
{issue_titles}

FIELDS TO FILL:
{chr(10).join(field_descriptions)}

CURRENT ISSUE:
Title: {issue['title']}
Description: {issue.get('body', 'No description provided.')}

DESCRIPTION TEMPLATE:
{config.description_template}

INSTRUCTIONS:
1. Analyze the issue title and description
2. Determine appropriate values for each field based on the context
3. Fill in the description template with relevant content
4. Return ONLY valid JSON with this structure:
{{
  "fields": {{
    "Epic": "value",
    "Category": "value",
    "Priority": "value",
    "Target Release": "value"
  }},
  "description": "filled template"
}}

IMPORTANT: Return valid JSON only. No markdown, no explanation."""

    return prompt


def main():
    print("=" * 60)
    print("AI Issue Writer - Starting")
    print("=" * 60)

    config = Config()

    repo_root = Path(__file__).parent.parent.parent
    agents_md_path = repo_root / "AGENTS.md"
    agents_md_content = None
    if agents_md_path.exists():
        agents_md_content = agents_md_path.read_text()
        print(f"  Found AGENTS.md ({len(agents_md_content)} chars)")
    else:
        print("  No AGENTS.md found, skipping")
    print()

    github_token = os.environ.get("GITHUB_TOKEN")
    llm_api_key = os.environ.get("LLM_API_KEY")
    repo_owner = os.environ.get("REPO_OWNER")
    repo_name = os.environ.get("REPO_NAME")
    issue_number = os.environ.get("ISSUE_NUMBER")

    if not all([github_token, llm_api_key, repo_owner, repo_name, issue_number]):
        print("ERROR: Missing required environment variables")
        print("Required: GITHUB_TOKEN, LLM_API_KEY, REPO_OWNER, REPO_NAME, ISSUE_NUMBER")
        sys.exit(1)

    print(f"\nRepository: {repo_owner}/{repo_name}")
    print(f"Issue: #{issue_number}")
    print(f"Dry Run: {config.dry_run}")
    print()

    github = GitHubClient(github_token, repo_owner, repo_name)
    llm = LLMClient(config.llm_api_url, config.llm_model, llm_api_key)

    print("Fetching issue details...")
    issue = github.get_issue(issue_number)
    print(f"  Title: {issue['title']}")
    print(f"  Current description: {len(issue.get('body', '') or '')} chars")
    print()

    if config.field_ids:
        print("Using field_ids from config (skipping GraphQL field fetch)")
        project_fields = []
        for name, field_id in config.field_ids.items():
            ft = config.field_types.get(name, {})
            options = ft.get("options")
            project_fields.append({
                "id": field_id,
                "name": name,
                "type": ft.get("type", "text"),
                "options": {opt: opt for opt in options} if options else None,
            })
        field_names = [f["name"] for f in project_fields]
        print(f"  Configured {len(project_fields)} fields: {', '.join(field_names)}")
        project_issues = []
        print("  Skipping project issues fetch (no GraphQL access needed)")
    else:
        print("Fetching project fields...")
        project_fields = github.get_project_fields(config.project_id)
        field_names = [f["name"] for f in project_fields]
        print(f"  Found {len(project_fields)} fields: {', '.join(field_names)}")
        print()
        print("Fetching project issues...")
        project_issues = github.get_all_project_issues(config.project_id)
        print(f"  Found {len(project_issues)} issues in project")
    print()

    print("Building LLM prompt...")
    prompt = build_prompt(config, issue, project_issues, project_fields, agents_md_content)
    print("  Prompt ready")
    print()

    print("Calling LLM...")
    try:
        result = llm.call(prompt)
    except Exception as e:
        print(f"ERROR: LLM call failed: {e}")
        sys.exit(1)
    print("  LLM response received")
    print()

    print("LLM Response:")
    print(f"  Fields: {json.dumps(result.get('fields', {}), indent=4)}")
    print(f"  Description length: {len(result.get('description', ''))} chars")
    print()

    if config.dry_run:
        print("DRY RUN MODE - No changes will be made")
        print("Would update:")
        for field_name, value in result.get("fields", {}).items():
            print(f"  - {field_name}: {value}")
        print("Would update description with generated content")
        print()
        print("Dry run complete")
        sys.exit(0)

    print("Updating issue...")

    project_id = config.project_id
    issue_node_id = issue.get("node_id")

    if config.field_ids:
        item_id = github.get_project_item_id(project_id, issue_node_id)
        if not item_id:
            print("  WARNING: Issue not found in project, adding it...")
            item_id = github.add_issue_to_project(project_id, issue_node_id)
            print(f"  Added to project with item_id: {item_id}")
    else:
        item_id = github.get_project_item_id(project_id, issue_node_id)
        if not item_id:
            print("  WARNING: Issue not found in project, adding it...")
            item_id = github.add_issue_to_project(project_id, issue_node_id)
            print(f"  Added to project with item_id: {item_id}")

    for field_name, value in result.get("fields", {}).items():
        field = next((f for f in project_fields if f["name"] == field_name), None)
        if not field:
            print(f"  WARNING: Field '{field_name}' not found in project, skipping")
            continue

        if field["type"] == "single_select":
            if field.get("options") and isinstance(field["options"], dict):
                option_id = field["options"].get(value)
                if option_id:
                    print(f"  Setting {field_name} = {value}")
                    github.update_project_item_single_select(project_id, item_id, field["id"], option_id)
                else:
                    print(f"  WARNING: Option '{value}' not found for field '{field_name}'")
            else:
                print(f"  Setting {field_name} = {value} (option_id must be provided by LLM)")
                github.update_project_item_single_select(project_id, item_id, field["id"], value)
        else:
            print(f"  Setting {field_name} = {value}")
            github.update_project_item_field(project_id, item_id, field["id"], value)

    print("  Updating description...")
    github.update_issue_body(issue_number, result.get("description", ""))

    if config.remove_trigger_label:
        print(f"  Removing label '{config.trigger_label}'...")
        github.remove_label(issue_number, config.trigger_label)

    print()
    print("=" * 60)
    print("AI Issue Writer - Complete")
    print("=" * 60)
    print("AI Issue Writer - Complete")
    print("=" * 60)


if __name__ == "__main__":
    main()
