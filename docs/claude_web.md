# Connecting from Claude on the web (claude.ai) and Claude Desktop

Claude supports remote MCP servers as **custom connectors**. Both the web app and
the desktop app use the same Settings screen.

> Replace `https://YOUR-SERVER.onrender.com/mcp` below with the actual server URL
> you were given.

## Requirements

- A **Claude Pro, Max, Team, or Enterprise** plan (custom connectors are not
  available on the free plan; on Team/Enterprise an admin may need to enable them).
- The deployed server URL - claude.ai cannot reach `localhost`.

## Add the connector

1. Open **Settings → Connectors**
   (web: click your initials → Settings; desktop: same menu).
2. Scroll to the bottom and click **Add custom connector**.
3. Fill in:
   - **Name:** `robotics-papers` (any name works)
   - **URL:** `https://YOUR-SERVER.onrender.com/mcp`
4. Click **Add**. No OAuth window will appear - this server doesn't require login.

## Enable it in a chat

In the chat input, open the **search & tools** menu (sliders icon) and make sure
the `robotics-papers` connector is toggled on. Then ask:

> Using the robotics-papers tools, what does recent CoRL work say about
> data-efficient imitation learning? Read the most relevant paper.

## Permissions

The first time Claude calls each tool you'll get an approval dialog - choose
**"Always allow"** to stop being asked. All tools are read-only (search and
retrieval only), so this is safe.

## Troubleshooting

- **Connector won't add / times out:** the server may be cold-starting (free
  Render tier sleeps when idle - the first request can take ~1 minute). Try again
  after a minute.
- **"This connector requires authentication":** the maintainer enabled a bearer
  token. claude.ai custom connectors don't support arbitrary auth headers - ask
  the maintainer for the token-free URL or use Claude Code instead.
- **Tools never get called:** explicitly mention "robotics-papers" or "the paper
  corpus" in your prompt, and check the connector is toggled on for that chat.

## Official docs

- Custom connectors via remote MCP:
  <https://support.claude.com/en/articles/11175166-getting-started-with-custom-connectors-using-remote-mcp>
  (if the link moves, search "custom connector" on <https://support.claude.com>)
