# ResearchMCP | Robotics Papers for your AI Assistant

Connect your AI assistant to a curated, searchable corpus of robotics research papers. Your
assistant can search it semantically, filter by venue, year, and topic, and read
entire papers while answering your questions.

## Connect your AI assistant

Just add 1 URL to your MCP list

```
https://researchmcp.onrender.com/mcp
```

Instructions for the most common LLM clients. See the [`docs/`](docs/) folder for
the detailed step-by-step guide per client:

- **Claude Code (terminal):**
  `claude mcp add --transport http robotics-papers https://researchmcp.onrender.com/mcp`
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
- **ICRA (IEEE International Conference on Robotics and Automation), 2019–2025:**
  [all proceedings](https://ieeexplore.ieee.org/xpl/conhome/1000639/all-proceedings)
  — IEEE's PDFs are subscription-only, so the corpus carries each paper's
  open-access copy (arXiv preprint or equivalent) where one exists
- **IROS (IEEE/RSJ International Conference on Intelligent Robots and Systems), 2019–2025:**
  [all proceedings](https://ieeexplore.ieee.org/xpl/conhome/1000393/all-proceedings)
  — same open-access approach as ICRA
- **L4DC (Learning for Dynamics & Control), 2020–2025:**
  [PMLR proceedings](https://proceedings.mlr.press/) — fully open-access
- **Humanoids (IEEE-RAS Int. Conf. on Humanoid Robots), 2019–2025** —
  open-access approach as ICRA
- **Journals, 2019–2025:** RA-L (IEEE Robotics and Automation Letters),
  T-RO (IEEE Transactions on Robotics), IJRR (International Journal of
  Robotics Research), and Science Robotics — open-access copies only,
  same approach as ICRA
- **NeurIPS / ICLR / ICML — robotics & policy-learning subset, 2019–2025:**
  keyword-filtered slice of the big ML venues (world models, imitation
  learning, model-based RL, robot policies; ~100–250 papers/yr each),
  open-access copies only
- **RLJ (Reinforcement Learning Journal / RLC), 2024–2025:**
  [rlj.cs.umass.edu](https://rlj.cs.umass.edu/) — full proceedings
- **Toyota Research Institute** (robotics division):
  [publications](https://www.tri.global/publications)
- **RAI Institute (Boston Dynamics AI Institute):**
  [papers](https://rai-inst.com/resources/papers/)
- **NVIDIA Seattle Robotics Lab:**
  [all publications](https://research.nvidia.com/labs/srl/publication/)
  (these carry their true publication venues: CVPR, ICRA, NeurIPS, RA-L, …)
- **Google Research:**
  [all publications](https://research.google/pubs/)

Each paper carries a `source_url` pointing back to the exact
proceedings/publication page it came from.