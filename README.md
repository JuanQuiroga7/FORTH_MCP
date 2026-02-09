# 🏢 Forth CRM — MCP Server

An **MCP (Model Context Protocol) server** for the [Forth CRM](https://client.forthcrm.com) platform. Lets AI assistants like Claude interact with your Forth CRM data — contacts, debts, settlements, enrollment, documents, tasks, and more.

Based on the [Forth CRM API](https://developer.setforth.com/api/forth-crm).

## What can it do?

| Area | Tools |
|------|-------|
| **Contacts** | Search, create, update, delete contacts |
| **Debts** | View all/enrolled/settled/unsettled debts, create, update |
| **Settlement Offers** | Create offers, update status, view by debt |
| **Enrollment** | View details, pause, resume payments |
| **Notes & Alerts** | Add/view notes and alerts on contacts |
| **Tasks** | Create, view, complete tasks |
| **Communication** | Send emails and SMS to contacts |
| **Documents** | View documents, generate from templates |
| **Transactions** | View contact transactions |
| **Workflow** | View/update contact stage & status |
| **Users & Teams** | List users, teams, current user |
| **Campaigns** | View marketing campaigns |
| **Utilities** | Search by phone, validate routing numbers |

**34 tools** total covering the full Forth CRM API surface.

## Project Structure

```
forthcrm-mcp-server/
├── server.py              # MCP server (stdio transport — local use)
├── server_http.py         # MCP server (HTTP/SSE transport — Railway)
├── forth_crm_client.py    # Forth CRM REST API client
├── requirements.txt       # Python dependencies
├── Procfile               # Railway process definition
├── railway.toml           # Railway deploy config
├── .env.example           # Environment variable template
├── .gitignore
└── README.md
```

## Prerequisites

- Python 3.10+
- A **Forth CRM API Key** — request one by emailing `support@setforth.com`

## Option A: Local Use (stdio)

### 1. Set your API key

```bash
export FORTH_API_KEY="your-api-key-here"
```

### 2. Configure Claude Desktop

Add to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "forthcrm": {
      "command": "python3",
      "args": ["/absolute/path/to/server.py"],
      "env": {
        "FORTH_API_KEY": "your-api-key-here"
      }
    }
  }
}
```

### 3. Configure Claude Code

```bash
claude mcp add forthcrm -e FORTH_API_KEY=your-key -- python3 /path/to/server.py
```

## Option B: Deploy to Railway (remote)

### 1. Push to GitHub

```bash
git init
git add .
git commit -m "Forth CRM MCP server"
gh repo create forthcrm-mcp-server --private --source=. --push
```

### 2. Deploy on Railway

1. Go to [railway.app](https://railway.app) → **New Project** → **Deploy from GitHub**
2. Select your repo
3. Go to **Variables** and add:
   ```
   FORTH_API_KEY = your-api-key-here
   ```
4. Go to **Settings → Networking → Generate Domain**
5. Your server is live 🎉

### 3. Connect your MCP client

```json
{
  "mcpServers": {
    "forthcrm": {
      "url": "https://your-app.up.railway.app/sse"
    }
  }
}
```

Or with Claude Code:
```bash
claude mcp add forthcrm --transport sse https://your-app.up.railway.app/sse
```

## API Endpoints (HTTP/SSE mode)

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/` | Health check |
| `GET` | `/sse` | SSE stream (connect here) |
| `POST` | `/messages?sessionId=...` | Send JSON-RPC messages |

## Example Usage

Once connected, you can ask Claude things like:

- *"Search for a contact named John Smith"*
- *"Show me all enrolled debts for contact 12345"*
- *"Create a note on contact 67890 saying they called about their settlement"*
- *"What's the workflow status for contact 11111?"*
- *"Send an email to contact 22222 using template 5"*
- *"Pause payments for contact 33333"*
- *"Get all settlement offers on debt 44444"*

## Security Notes

- Your API key is scoped to your company's access level in Forth CRM
- API keys are limited to the scope of the user's shared company hierarchy
- The server never logs or exposes your API key
- On Railway, always use the **Variables** panel (never commit keys to the repo)

## API Documentation

Full Forth CRM API docs: https://developer.setforth.com/api/forth-crm

To request an API key: email `support@setforth.com`

## License

MIT
