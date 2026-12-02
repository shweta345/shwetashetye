---
title: "About"
description: "Who I am and how I work."
---

I'm Shweta Shetye, a technical writer turned content systems engineer, based in Navi Mumbai.

I've written documentation for enterprise software since 2006, at Lionbridge, IBM, and Protegrity. Over that time the work moved from DITA and structured authoring to docs-as-code. Today I focus on the systems around the content:

- **Quality gates:** prose linting with Vale, link checks, and end-to-end tests that confirm the docs match the product.
- **Structure:** information architecture, content types, and typed front matter that tools can rely on.
- **Machine readability:** `llms.txt`, clean chunking, and retrieval-friendly docs that AI agents can use without guessing.

## How this site works

This site uses the same practices. Every change runs through Vale and Playwright checks in CI. It publishes [llms.txt](/llms.txt) for language models and [health.json](/health.json) with its own check results. The [status page](/status/) shows those results.

Source: [github.com/shweta345/shwetashetye](https://github.com/shweta345/shwetashetye)
