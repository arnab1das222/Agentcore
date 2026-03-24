# Multi-Agent Framework

Built with [Strands Agents SDK](https://github.com/strands-agents/sdk-python) and [Amazon Bedrock AgentCore](https://aws.github.io/bedrock-agentcore-starter-toolkit/).

## Agents

| Agent | Responsibility |
|-------|---------------|
| Orchestrator | Routes tasks to specialists, combines results |
| Jira Agent | Issue management, JQL search, status transitions |
| Database Agent | SQL queries, schema inspection, write operations |
| Python Agent | Code execution, script running, shell commands |

## Setup

```bash
cd multiagent-framework
pip install -r requirements.txt
cp .env.example .env
# Fill in your credentials in .env
```

## Run locally

```bash
python app.py "Query the orders table and create a Jira ticket for any failed orders"
```

## Deploy to AgentCore

```bash
agentcore deploy --name multiagent-framework --region us-east-1
```

## Architecture

The orchestrator uses the **supervisor pattern** — each specialist agent is wrapped as a `@tool`. The LLM decides which specialist(s) to call based on the user's request. No explicit routing logic needed.

```
User Request
     │
     ▼
Orchestrator Agent
  ├── jira_specialist(task)    → Jira Agent
  ├── database_specialist(task) → Database Agent
  └── python_specialist(task)  → Python Agent
```
