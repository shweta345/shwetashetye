---
title: "5 open-source tools turning production documentation into an inspectable AI stack"
date: "2026-12-07"
description: "Five open-source GitHub projects that bring version-safe retrieval, zero-cluster tutorials, MCP servers, staging QA, and prompt logging to production docs."
tags: ["ai-docs", "mcp", "pgvector", "docs-as-code"]
---

Developers have the sharpest hype radar on earth. One broken code sample, or one "Ask AI" docs widget that confidently recommends a deprecated `v1` flag to a customer running `v3`, and an engineer will close the tab and distrust your entire product.

What I have learnt working around developer documentation and cloud databases is that most "AI-ready docs" initiatives fail because of trivial reasons where teams hurry to bolt a black-box chat widget onto their existing HTML site without fixing how documentation is stored, filtered by version, exposed to coding agents, or QA-tested before a release.

In a mature documentation development lifecycle (DDLC), every stage is inspectable. Writers lint prose, engineers review pull requests, and staging builds let you preview pages before customers see them. Bringing AI and agent workflows into production docs requires that same discipline.

Here are five open-source GitHub projects that map cleanly onto a real production documentation stack, along with concrete ways to use each one.

## 1. Version-safe semantic search in production: `pgvector/pgvector`

- **Repository:** [github.com/pgvector/pgvector](https://github.com/pgvector/pgvector) *(created by Andrew Kane)*

One of the most common bugs in AI documentation search happens when teams dump raw Markdown chunks into a standalone vector index with zero relational metadata. Vector similarity search lets a database match documentation by meaning rather than exact keywords. That helps when a user searches *"connection keeps dropping"* and your guide calls it *"idle socket timeout."*

However, pure meaning-matching without strict metadata filters is dangerous in enterprise software. If your `v1` legacy guide has wording closer to the user's question than your `v3` guide, an unfiltered vector query will hand the user deprecated commands.

Because `pgvector` runs directly inside PostgreSQL, your documentation embeddings live right next to standard SQL columns for product version, SDK language, and lifecycle status:

```sql
SELECT title, url, section_markdown
FROM documentation_chunks
WHERE product_version = 'v3.2'
  AND sdk_language = 'python'
  AND doc_status = 'current'
ORDER BY embedding <=> $1
LIMIT 5;
```

**Where it fits in the docs lifecycle:** Your production retrieval layer respects release branches and deprecations with the same relational guarantees as the rest of your backend.

## 2. Zero-cluster interactive tutorials: `lancedb/lancedb`

- **Repository:** [github.com/lancedb/lancedb](https://github.com/lancedb/lancedb) *(Chang She and the LanceDB team)*

If you build developer tutorials or hands-on workshops for AI and data products, setup friction is the silent killer of adoption. Asking a developer to provision a cloud cluster, configure IAM roles, and manage VPC networking just to test a 15-line retrieval quickstart causes massive drop-off before Step 2.

LanceDB is an open-source, embedded multimodal vector database built on the columnar Lance format. Because it runs in-process straight against a local directory (much like SQLite does for relational data), you can ship self-contained Python scripts and one-click Google Colab notebooks right inside your production documentation:

```python
import lancedb

db = lancedb.connect("./local_docs_index")
table = db.open_table("api_guides")

results = (
    table.search(query_vector)
    .where("version = 'v3.2' AND doc_status = 'current'")
    .limit(3)
    .select(["title", "slug", "content"])
    .to_list()
)
```

**Where it fits in the docs lifecycle:** Developers and workshop attendees can clone a companion tutorial repo or open a notebook and run real hybrid/vector queries in thirty seconds without infrastructure setup, while still seeing proper SQL-style `.where()` metadata filtering in action.

## 3. Exposing docs to coding agents: `PrefectHQ/fastmcp`

- **Repository:** [`github.com/PrefectHQ/fastmcp`](https://github.com/PrefectHQ/fastmcp) *(created by Jeremiah Lowin)*

A growing share of developers no longer open a browser tab first when they get stuck. They ask Cursor, Claude Code, or Gemini CLI directly inside their editor. Anthropic's Model Context Protocol (MCP) gives those coding agents a standard way to pull context from external tools and documentation servers, yet writing raw protocol handlers from scratch adds unnecessary boilerplate.

`FastMCP` lets a documentation or DevEx engineer wrap existing versioned docs and search endpoints into a clean Python MCP server using simple decorators:

```python
from fastmcp import FastMCP

mcp = FastMCP(name="ProductDocsServer")

@mcp.resource("docs://quickstart/python")
def get_python_quickstart() -> str:
    """Return the canonical, current Python quickstart in clean Markdown."""
    with open("docs/v3/python-quickstart.md", encoding="utf-8") as f:
        return f.read()

@mcp.tool()
def search_versioned_docs(query: str, version: str = "v3.2") -> list[dict]:
    """Search official production documentation filtered to an exact release version."""
    # Connect to your pgvector or LanceDB index here
    return run_filtered_search(query=query, version=version)

if __name__ == "__main__":
    mcp.run()
```

**Where it fits in the docs lifecycle:** Notice how `@mcp.tool()` docstrings and parameter defaults (`version: str = "v3.2"`) become part of your user interface for agents. Technical writers play a critical role here by creating crisp descriptions that guide the agent cleanly on the first try.

## 4. Staging previews for agent experience: `modelcontextprotocol/inspector`

- **Repository:** [github.com/modelcontextprotocol/inspector](https://github.com/modelcontextprotocol/inspector) *(Model Context Protocol)*

No serious documentation team publishes a major release without opening the staging build in a browser to check layout, broken tables, and navigation flows. Yet many teams ship MCP servers or agent-facing docs endpoints completely blind, guessing at what the coding agent actually receives.

The official MCP Inspector acts like Postman (or browser DevTools) for your MCP server. You don't even need to install it globally:

```bash
# Test your local FastMCP server interactively in a browser UI
npx @modelcontextprotocol/inspector python docs_server.py
```

If you haven't built a custom MCP server yet and simply want to see how an agent browses a local `docs/` directory, run it against the reference filesystem server in ten seconds:

```bash
npx -y @modelcontextprotocol/inspector npx @modelcontextprotocol/server-filesystem ./docs
```

**Where it fits in the docs lifecycle:** Treat the Inspector as your pre-release QA gate for Agent Experience (AX). Before shipping, check three things in the Inspector UI:
1. Are your tool descriptions and parameter schemas clear enough that an agent won't guess wrong arguments?
2. Do returned Markdown payloads stay concise, or does one tool call dump 80 KB of bloated text that blows up the agent's context window?
3. Are error responses informative when a user passes an invalid version string?

## 5. Local prompt and audit logging in SQLite: `simonw/llm`

- **Repository:** [github.com/simonw/llm](https://github.com/simonw/llm) *(created by Simon Willison)*

When documentation teams use LLMs during authoring (for instance, auditing a draft against style rules, checking whether a migration guide missed breaking flags, or testing how a model summarizes a new API page), running ad-hoc checks inside web chat tabs leaves zero audit trail. Nobody remembers which prompt or model version produced which result last sprint.

Simon Willison's `llm` CLI brings those checks into the terminal and automatically records every prompt, model, token count, and response in a local SQLite database:

```bash
# Test how a model extracts breaking changes from a draft migration guide
cat docs/v3/migration.md | llm -s "List every breaking flag or config change mentioned in this guide. Do not infer changes not explicitly stated."

# Inspect your recent prompt runs and outputs from the local SQLite log
llm logs -n 5
```

**Where it fits in the docs lifecycle:** Storing prompt experiments in SQLite turns "prompt tweaking by gut feel" into an inspectable engineering log you can query, compare across model upgrades, and share across a documentation team.

If you only have five minutes this week, start with **#4**: run `npx @modelcontextprotocol/inspector` against an MCP endpoint or your local `./docs` folder. Seeing your documentation payloads raw, exactly as a coding agent sees them, immediately sharpens how you structure content for both humans and machines.

## Sources

- Andrew Kane: [`pgvector`](https://github.com/pgvector/pgvector) (GitHub)
- LanceDB: [`lancedb`](https://github.com/lancedb/lancedb) (GitHub)
- Jeremiah Lowin / PrefectHQ: [`fastmcp`](https://github.com/PrefectHQ/fastmcp) (GitHub)
- Model Context Protocol: [`inspector`](https://github.com/modelcontextprotocol/inspector) (GitHub)
- Simon Willison: [`llm`](https://github.com/simonw/llm) (GitHub)
