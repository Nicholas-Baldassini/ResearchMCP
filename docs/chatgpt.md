# Connecting from ChatGPT

ChatGPT supports remote MCP servers through **connectors** with developer mode
enabled.

> Replace `https://YOUR-SERVER.onrender.com/mcp` below with the actual server URL
> you were given.

## Requirements

- A **ChatGPT Plus, Pro, Business, Enterprise, or Edu** plan (connectors are not
  available on free accounts; on workspace plans an admin may need to allow them).
- The deployed server URL - ChatGPT cannot reach `localhost`.

## Enable developer mode (once)

1. Open **Settings** (your profile picture → Settings).
2. Go to **Apps & Connectors** (sometimes just "Connectors").
3. Open **Advanced settings** and toggle **Developer mode** on.

## Add the connector

1. Back in **Settings → Apps & Connectors**, click **Create** (or "Add connector").
2. Fill in:
   - **Name:** `robotics-papers`
   - **MCP server URL:** `https://YOUR-SERVER.onrender.com/mcp`
   - **Authentication:** *No authentication*
3. Confirm the trust prompt and save.

## Use it

In a new chat, open the **+** (tools) menu, choose **Developer mode** /
your connector, and ask:

> Search the robotics-papers corpus for recent work on dexterous manipulation
> with tactile sensing and summarize the main approaches. Read the best paper.

Because every tool on this server is marked **read-only** (`readOnlyHint`),
ChatGPT runs them without the per-call write-confirmation dialogs.

## Limitations worth knowing

- **Deep research mode** requires connectors to expose tools named exactly
  `search` and `fetch`; this server uses richer tools (`search_papers`,
  `read_paper`, …), so use it in **normal chat / developer mode**, not deep
  research.
- Connector availability and menus shift frequently in ChatGPT - if a menu name
  above doesn't match, look for "connectors" in Settings.

## Official docs

- Connectors in ChatGPT: <https://help.openai.com/en/articles/11487775-connectors-in-chatgpt>
- Developer mode (full MCP tool support): <https://platform.openai.com/docs/guides/developer-mode>
