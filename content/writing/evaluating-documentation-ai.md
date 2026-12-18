---
title: "Evaluating documentation.ai for production docs"
date: "2026-12-18"
description: "A hands-on production checklist evaluating documentation.ai across Git sync, Confluence CQL, OpenAPI, MCP servers, SKILL.md, style checks, and pricing."
tags: ["ai-docs", "developer-experience", "mcp", "docs-as-code"]
---

More often than not, contributions to your docs are not singularly through writers. They might be the closest to the documentation set, but every enterprise documentation team eventually runs into an organizational split of contributors. Product managers, support leads, and solutions engineers live in Confluence and want a visual editor where they can fix a paragraph without touching a terminal. Technical writers and DevEx engineers want Markdown in Git, branch previews, style checks, and pull-request reviews before a single line reaches production.

When evaluating [Documentation.AI](https://documentation.ai/docs) against a production checklist, what stood out was the ease to use both two-way Git workflows with a browser editor and a live Confluence query bridge.

## Quick evaluation scorecard

| Evaluation area | What Documentation.AI supports | Key caveat or tier gate |
| :--- | :--- | :--- |
| **Importing existing docs** | Built-in migrator (Confluence, Notion, GitBook, Docusaurus, Mintlify) + GitHub/GitLab sync | Requires mapping site structure into `documentation.json` and `.mdx` |
| **Non-tech authoring & Confluence** | Browser WYSIWYG Visual Editor + live OAuth Confluence connector via CQL | Editing and publishing cost 0 credits; AI drafting uses credits |
| **Tech authoring & external IDEs** | Two-way GitHub/GitLab sync (VS Code, Cursor, Neovim) + Authoring MCP server | No public standalone npm CLI for offline local preview builds |
| **Personalization & access** | Brand/variant dimensions in `documentation.json`; role-based views via Ed25519 JWT or OAuth 2.0 | JWT/OAuth private docs and `accessRoles` require Pro ($159/mo) |
| **OpenAPI & SDK support** | OpenAPI 3.0+ import, live API Playground, dynamic cURL and language request snippets | Not a standalone SDK package generator/publisher (unlike Fern or Speakeasy) |
| **Agent & LLM readiness** | Auto-generated `/llms.txt`, Reader MCP server, and Authoring MCP server | Zero-config right out of the box across plans |
| **`SKILL.md`, drafting rules & style checks** | Syncs `.documentation-ai/skills/assistant/*/SKILL.md` from Git; 500-word Custom Instructions; PR/scheduled *Style Guide Enforcement* automations | `SKILL.md` sync targets the on-site Assistant (not `.agents/skills/`); style audits are LLM-driven rather than deterministic Vale checks |
| **Feedback to CL / PR loop** | *Self-Heal by User Feedback* automation drafts fixes onto review branches / Git PRs | Never auto-publishes to main; always requires human merge approval |
| **CI/CD & connectors** | PR-merge and scheduled triggers across GitHub, GitLab, Jira, Linear, Slack, Intercom, Plain | Bitbucket is not listed among native Git integrations |
| **Analytics & reporting** | Page views, search terms, Ask AI query logs with low-confidence flags, GA4, PostHog | Advanced analytics require Pro ($159/mo) |
| **Free tier & BYOK LLM configs** | $0 Starter tier: 1 project, 5 editor seats, custom domain, no published hard page cap, 10k one-time AI credits | Managed LLM pool only on standard tiers (no self-serve BYOK API key UI) |

## 1. Bringing in an existing doc set

You can bring an existing documentation set into [Documentation.AI](https://documentation.ai/docs) through two paths:

1. **Automated platform migrator:** If you are moving off Confluence, Notion, GitBook, Docusaurus, or Mintlify, the built-in migrator copies pages word for word, reconstructs your sidebar tree, downloads embedded images into Documentation.AI's hosted media library, and builds redirect maps so existing search URLs do not break.
2. **Git repository sync:** If your docs already live in Markdown, you connect GitHub or GitLab under `Settings -> Git Settings` and point the platform at your deployment branch.

Content files run on Markdown and **MDX (`.mdx`)** with YAML frontmatter. Instead of folder-inferred routing, site hierarchy, tabs, brand colors, OpenAPI bindings, and analytics live in a single root **`documentation.json`** file:

```json
{
  "name": "Core Platform Docs",
  "initialRoute": "getting-started/overview",
  "navigation": {
    "tabs": [
      {
        "tab": "Guides",
        "groups": [
          {
            "group": "Getting Started",
            "pages": [
              { "title": "Overview", "path": "getting-started/overview" }
            ]
          }
        ]
      },
      {
        "tab": "API Reference",
        "groups": [
          {
            "group": "REST Endpoints",
            "openapi": "api-reference/openapi.yaml"
          }
        ]
      }
    ]
  }
}
```

If your existing Docusaurus or custom React docs rely on bespoke JSX components, you will need to swap those imports to Documentation.AI's built-in MDX components (such as `<Callout>`, `<Steps>`, `<Tabs>`, and `<Cards>`).

## 2. Creating a new doc set: Non-tech SMEs vs. technical writers

To spin up a new documentation project from scratch, the minimum technical bar is zero Git, terminal, or YAML knowledge. Non-technical contributors work inside a browser-based **Visual Web Editor** that feels familiar to Confluence or Notion users, paired with a workspace-aware [AI Documentation Agent](https://documentation.ai/docs/ai/ai-documentation-agent) in the bottom-right corner that formats raw notes into structured `<Steps>`, `<Tabs>`, callouts, or Mermaid diagrams.

Its [Confluence Connector](https://documentation.ai/docs/connectors/confluence) is a practical bridge for cross-functional teams. You authorize Confluence via OAuth and let the Documentation Agent query internal spaces live at runtime using **Confluence Query Language (CQL)**. SMEs keep writing rough specs in Confluence, while writers pull verified context into customer-facing drafts without maintaining duplicate wikis.

Technical writers and engineers do not have to touch the browser editor. With two-way GitHub or GitLab sync enabled, you clone the repo and author `.mdx` files and `documentation.json` in **any local editor** such as VS Code, Cursor, Windsurf, JetBrains, or Neovim. You can also write and publish pages straight from Cursor or Claude Code through Documentation.AI's [Authoring MCP Server](https://documentation.ai/docs/setup) (`https://api.documentation.ai/mcp`).

## 3. Personalization and role-based views

Personalization works at two levels:

- **Context and variant dimensions:** In `documentation.json`, you can organize multi-SDK, multi-version, and light/dark brand layouts so readers switch product variants cleanly without duplicate doc trees.
- **Identity and role-based filtering:** Through [Access Control](https://documentation.ai/docs/customize/access-control/overview), you authenticate readers via **Ed25519 asymmetric JWTs** or **OAuth 2.0** and pass an `accessRoles` array inside the token payload (for example, `["enterprise", "sre"]`). Pages tagged with matching `access-roles` metadata render dynamically only for authorized customer tiers or internal roles. For in-app embedded documentation, your backend exchanges a secret key at `POST /api/v1/embed/reader-tokens` and passes the single-use token to `DocumentationAI.identify(token)` so signed-in users inherit their product context automatically.

*(Note: JWT/OAuth private docs and role-based permissions require the Pro plan.)*

## 4. OpenAPI and SDK support

[API documentation](https://documentation.ai/solutions/api-documentation) natively supports **OpenAPI 3.0+** specifications:

- Pointing a navigation group in `documentation.json` at `api-reference/openapi.yaml` auto-generates endpoint reference pages, parameter schemas, status-code response blocks, and a live interactive **API Playground** ("Try it" console) supporting your configured auth schemes.
- You can run in **Auto mode** (full reference generated from the spec), **Custom mode** (embedding the interactive playground and examples inside hand-authored MDX explanations), or hide internal routes via a `hidden-apis` array (such as `"DELETE /users/{id}"`).

One caveat that might be important to teams looking for automatic SDK sample generation is that the API reference dynamically compiles cURL and language/SDK request snippets as readers edit playground parameters. However, Documentation.AI is **not** an SDK code generator and package publisher. If you need a pipeline that compiles your OpenAPI spec into strongly typed Python, TypeScript, and Go SDKs and publishes them to PyPI or npm, you will still have to pair it with a tool like Fern or Speakeasy.

## 5. Agent readiness, `SKILL.md` pickup, custom drafting instructions, and style guide checks

Configuring a site for [AI agent consumption](https://documentation.ai/solutions/ai-ready-documentation) requires almost zero manual setup:

1. **`/llms.txt` by default:** Every site automatically publishes an `llms.txt` index at its root so LLMs and search agents discover clean Markdown structure instead of scraping heavy client-side HTML.
2. **Dual Model Context Protocol (MCP) servers:** MCP is an open standard that lets AI assistants call external tools and data sources through structured endpoints instead of scraping HTML pages. Documentation.AI hosts both a **Reader MCP Server** (so a customer's Cursor or Claude Code session can query your live docs and OpenAPI schemas directly) and an **Authoring MCP Server** (`https://api.documentation.ai/mcp`) for your internal team.

### Does it pick up `SKILL.md` files automatically from your Git repo?

**Yes, for its on-site AI Assistant, provided they live in Documentation.AI's specific folder convention.** Under [Assistant Skills](https://documentation.ai/docs/ai/assistant-skills), Documentation.AI syncs `SKILL.md` files straight from your Git repository when placed alongside `documentation.json` under `.documentation-ai/skills/assistant/`:

```text
.documentation-ai/
└── skills/
    └── assistant/
        └── api-rate-limits/
            └── SKILL.md
```

Two caveats apply:

- **Path scoping:** It looks specifically in `.documentation-ai/skills/assistant/<skill-name>/SKILL.md` to steer the site's reader Assistant. It does **not** automatically harvest `.agents/skills/` folders from an application codebase or host a public `/.well-known/skills/` registry for external CLI installation.
- **Global vs. skill-level assistant rules:** Under `Settings -> AI Assistant -> Controls` ([AI Assistant](https://documentation.ai/docs/ai/ai-assistant)), you also get a global **Custom Instructions** box (capped at **500 words**) applied to every reader answer for baseline tone and fallback rules, keeping specialized workflows modular inside `SKILL.md` files.

### How it handles custom drafting instructions and style guide checks

Documentation.AI spreads editorial style rules and drafting guardrails across your IDE, its browser agent, and background audits. When technical writers draft through Git sync or the [Cursor and Authoring MCP workflow](https://documentation.ai/docs/write-and-publish/cursor), repository rule files (`.cursor/rules/`, `AGENTS.md`, `CLAUDE.md`, or local `SKILL.md` playbooks) enforce active voice, banned filler words, terminology maps, and when to format lists into native `<Steps>`, `<Tabs>`, or `<Callout>` MDX components. Inside the browser Web Editor, the [AI Documentation Agent](https://documentation.ai/docs/ai/ai-documentation-agent) reads Markdown style guides from your connected repository alongside your prompt instructions to structure drafts consistently.

For ongoing enforcement, [Automations](https://documentation.ai/docs/ai/automations) run Style Guide Enforcement and Grammar & Spelling Audits on pull-request merges or a set schedule and let writers click **Chat with Agent** to push fixes onto a review branch, though teams requiring deterministic, zero-tolerance CI failures should still run Vale in GitHub Actions or GitLab CI on the synced repository.

## 6. Analytics, feedback-to-CL automation, and the CI/CD loop

[Documentation.AI](https://documentation.ai/blog/ai-documentation-for-ai-agents-and-llms) tracks page views, search queries, reader ratings, and **Ask AI Assistant analytics**. The highest-signal report for a technical writer is its **low-confidence answer log**, which flags exact reader questions where the Ask AI assistant could not find clear ground truth in your published pages.

For product analytics pipelines, you can configure **Google Analytics 4** (`measurementId`) and **[PostHog](https://documentation.ai/docs/integrations/posthog)**.

### Does it create CLs / PRs automatically from feedback?

**Yes, strictly as reviewable branches and pull requests.** When you enable the *User & Agent Feedback* connector alongside the *Self-Heal by User Feedback* automation, reader comments, low-confidence AI queries, and linked support tickets trigger the Documentation Agent to locate affected pages, draft fixes, and commit them to a **dedicated branch or GitHub/GitLab Pull Request**. Nothing ever auto-publishes straight to production without a human reviewer approving the diff.

### Bringing in the CI/CD loop and supported tools

Event-driven **[Automations](https://documentation.ai/docs/ai/automations)** run on two primary CI/CD triggers:

- **Pull request merge triggers:** Merging an engineering code PR in **GitHub** or **GitLab** automatically kicks off *Documentation Update from Code*, *API Sync from Code*, or *Style Guide Enforcement* jobs, opening a companion docs branch with proposed updates and a preview build.
- **Scheduled triggers:** Daily, weekly, or monthly runs for broken-link audits, grammar checks, and content hygiene.
- **Supported ecosystem connectors:** **GitHub, GitLab, Jira, Confluence, Linear, Notion, HubSpot, Intercom, Plain, and Slack**, plus a REST API authenticated with `dai_` keys. *(Teams on Bitbucket should note it is not listed as a native Git provider.)*

## 7. Pricing, free-tier document limits, and BYOK LLM configs

According to [Documentation.AI's pricing page](https://documentation.ai/pricing):

- **Starter ($0 forever):** 5 editor seats, **1 documentation project**, custom domain, Visual Editor, Git sync, OpenAPI playground, MCP servers, and **10,000 one-time AI credits**.
- **Standard ($55/month billed yearly):** 10 editor seats, 2 projects, **10,000 AI credits/month** (with up to 50% rollover), password-protected docs, API keys, and external sources for Ask AI.
- **Pro ($159/month billed yearly):** Unlimited editor seats, 4 projects, **30,000 AI credits/month**, private docs with JWT/OAuth login and RBAC, advanced analytics, PDF export, and migration support.
- **Enterprise (Custom):** Custom projects and credit pools, SAML/OIDC SSO, SCIM provisioning, and custom SLAs.

**Can you bring your own LLM configs (BYOK)?**
**Not on self-serve tiers.** Both the embedded Ask AI Assistant and the Documentation Agent run through Documentation.AI's managed model orchestration and credit ledger rather than a self-serve dashboard where you paste your own OpenAI, Anthropic, or AWS Bedrock API keys. Custom model isolation requires an Enterprise agreement, though your own BYOK coding agents (Cursor, Claude Code, custom MCP clients) can consume and author docs freely through `/llms.txt` and the MCP endpoints.

## Verdict: Why documentation.ai makes a good solution and when not

Among its competitors, Documentation.AI is very liberal with its quotas and features that it lets you play with even on the free tier, which means there is low friction for you to try out the product. The setup ease is also ideal if you have a mix of authors who are probably not comfortable with the Markdown world. It also gives you MCP servers by default for coding agents. Getting unlimited editor seats, Git-synced `.documentation-ai/skills/assistant/` skills, JWT RBAC, and MCP hosting at $159/month on Pro also undercuts several competing developer-portal tiers.

Although everything stands out as a good deal, inability to run localhost CLI builds for any offline workflows and SDK sample generation might be a deterrent to invest in the Pro plan. These might already be on the roadmap for the product, but these aren't reason enough to not invest in a POC with your existing doc set and experience the features.

## Sources

- Documentation.AI: [Product Documentation Overview](https://documentation.ai/docs)
- Documentation.AI: [Setup and Authoring MCP Server (`https://api.documentation.ai/mcp`)](https://documentation.ai/docs/setup)
- Level Up Coding (`gitconnected`): [Mintlify Alternative: Documentation.AI Practitioner Review](https://levelup.gitconnected.com/mintlify-alternative-documentation-ai-505cc8c57706)
