# ResearchMCP | Robotics Papers for your AI Assistant

Connect your AI assistant to a curated, searchable corpus of robotics research papers. Your
assistant can search it semantically, filter by venue, year, and topic, and read
entire papers while answering your questions.

## Connect your AI assistant

Just add 1 URL to your MCP list

```
https://YOUR-SERVER.onrender.com/mcp
```

Instructions for the most common LLM clients. See the [`docs/`](docs/) folder for
the detailed step-by-step guide per client:

- **Claude Code (terminal):**
  `claude mcp add --transport http robotics-papers https://YOUR-SERVER.onrender.com/mcp`
- **Claude (web / desktop):** Settings → Connectors → *Add custom connector* → paste the URL
- **ChatGPT:** enable Developer mode (Settings → Apps & Connectors → Advanced), then add the URL as a connector
- **Cursor:** Settings → MCP → *Add new MCP server* → paste the URL

| Client | Detailed guide |
|---|---|
| Claude Code (terminal) | [docs/claude_code.md](docs/claude_code.md) |
| Claude on web / Claude Desktop | [docs/claude_web.md](docs/claude_web.md) |
| ChatGPT | [docs/chatgpt.md](docs/chatgpt.md) |
| OpenAI Codex CLI | [docs/codex.md](docs/codex.md) |
| Gemini CLI | [docs/gemini_cli.md](docs/gemini_cli.md) |
| Google Antigravity | [docs/antigravity.md](docs/antigravity.md) |
| Cursor | [docs/cursor.md](docs/cursor.md) |
| Windsurf | [docs/windsurf.md](docs/windsurf.md) |
| VS Code (GitHub Copilot) | [docs/vscode.md](docs/vscode.md) |
| Anything else (generic MCP) | [docs/other_clients.md](docs/other_clients.md) |

## Why this beats a web-connected LLM

A normal assistant with internet access sees abstracts, blog posts, and SEO
summaries. This
server gives your assistant the **actual full text** of every paper in the
corpus (including proceedings too recent to be in any model's training data),
precise filters, and the ability to read papers end-to-end before answering.

Examples:

> *"What are the current bottlenecks in humanoid locomotion research? Read the
> most relevant papers before answering."*

The assistant reads introductions and limitations sections across the corpus and
synthesizes from real full data.

> *"Trace how imitation learning for manipulation evolved from CoRL 2019 to
> CoRL 2025. What assumptions changed?"*
## Tools your assistant gets

| Tool | Purpose |
|---|---|
| `find_papers(query, top_k, category?, venue?, year_from?, year_to?)` | Discover papers by topic (semantic search over abstracts) |
| `search_papers(query, top_k, category?, venue?, year_from?, year_to?)` | Hybrid semantic + keyword search over full-text passages |
| `read_paper(paper_id, offset?)` | Full paper text, paginated at 40k characters |
| `list_venues()` | Venues in the corpus with descriptions, paper counts, and year ranges |
| `list_categories()` | Research topic categories with paper counts |
| `list_papers(category?, venue?, year_from?, year_to?, limit?, offset?)` | Browse papers with filters |

Venue filters are case-insensitive prefix matches: `venue="RSS"` covers every
RSS year, `venue="CoRL 2024"` just that one. Every result carries a
`source_url` linking back to the paper's official page.

## Included papers

Every publication in the corpus comes from one of these listings:

- **RSS (Robotics: Science and Systems):**
  [2026](https://www.roboticsproceedings.org/rss22/index.html) ·
  [2025](https://www.roboticsproceedings.org/rss21/index.html) ·
  [2024](https://www.roboticsproceedings.org/rss20/index.html) ·
  [2023](https://www.roboticsproceedings.org/rss19/index.html) ·
  [2022](https://www.roboticsproceedings.org/rss18/index.html) ·
  [2021](https://www.roboticsproceedings.org/rss17/index.html) ·
  [2020](https://www.roboticsproceedings.org/rss16/index.html) ·
  [2019](https://www.roboticsproceedings.org/rss15/index.html)
- **CoRL (Conference on Robot Learning):**
  [2025](https://proceedings.mlr.press/v305/) ·
  [2024](https://proceedings.mlr.press/v270/) ·
  [2023](https://proceedings.mlr.press/v229/) ·
  [2022](https://proceedings.mlr.press/v205/) ·
  [2021](https://proceedings.mlr.press/v164/) ·
  [2020](https://proceedings.mlr.press/v155/) ·
  [2019](https://proceedings.mlr.press/v100/)
- **NVIDIA Seattle Robotics Lab:**
  [all publications](https://research.nvidia.com/labs/srl/publication/)
  (these carry their true publication venues: CVPR, ICRA, NeurIPS, RA-L, …)
- **Google Research:**
  [all publications](https://research.google/pubs/)

Each paper carries a `source_url` pointing back to the exact
proceedings/publication page it came from.