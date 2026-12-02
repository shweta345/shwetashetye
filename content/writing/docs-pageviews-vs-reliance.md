---
title: "Docs pageviews are dipping. Reliance on docs isn't."
date: "2026-12-01"
description: "Why falling documentation traffic doesn't mean docs matter less, and three shifts for docs and content teams."
tags: ["documentation-metrics", "ai-search", "agent-skills", "content-strategy"]
---

There was a time when any stakeholder would look at page views for a documentation page and call out the technical writing team to "optimize" for SEO. Perspectives might have changed, but dipping page views and the recent fact that developers are looking at Cursor, Claude, or Google AI summaries for answers, makes one wonder about whether technical writers and content teams still matter?

What I have learnt looking at the actual industry data is that lower pageviews do not mean lower reliance on official docs. Quite the opposite is happening:

## People still read your answers, through an AI intermediary

[Pew Research Center found](https://www.pewresearch.org/short-reads/2025/07/22/google-users-are-less-likely-to-click-on-links-when-an-ai-summary-appears-in-the-results/) that users click an organic link on only 8% of searches when an AI summary appears, down from 15% without one. [SparkToro also reported](https://sparktoro.com/blog/in-2026-less-than-one-third-of-google-searches-still-send-a-click/) that roughly 68% of US Google searches now end without a click. People still consume your answers, just through an AI intermediary.

## Docs are still the ground truth

[Stack Overflow's 2025 Developer Survey](https://survey.stackoverflow.co/2025/ai) showed developer trust in AI accuracy dropped from 43% in 2024 to 33% in 2025, while 46% actively distrust AI output. When a coding assistant invents a fake API flag, official documentation remains the only ground truth engineers trust to verify it.

## Three shifts worth making now

What changes can you make now to bring forth measurable impact?

1. **Retire raw pageviews as your sole KPI.** Pair human visits with AI bot logs (like `OAI-SearchBot` and `ClaudeBot`), citation spot-checks, and support ticket deflection so leadership sees the full picture.

2. **Stop pouring hours into basic "What is X" intros.** Models summarize definitions for free. Spend your energy on versioned edge cases, regulated-industry constraints, failure modes, and tested code samples that AI cannot guess.

3. **Package your docs for agents, not just browsers.** Tom Johnson on *I'd Rather Be Writing* [highlights the shift toward Agent Skills](https://idratherbewriting.com/blog/all-about-skills-intro). Agent Skills are structured Markdown instruction files (`SKILL.md`) that teach coding assistants how to apply your product rules accurately instead of hallucinating.

## Sources

- Pew Research Center: [Google users are less likely to click on links when an AI summary appears in the results](https://www.pewresearch.org/short-reads/2025/07/22/google-users-are-less-likely-to-click-on-links-when-an-ai-summary-appears-in-the-results/) (July 2025)
- SparkToro: [In 2026, less than one-third of Google searches still send a click](https://sparktoro.com/blog/in-2026-less-than-one-third-of-google-searches-still-send-a-click/)
- Stack Overflow: [2025 Developer Survey, AI section](https://survey.stackoverflow.co/2025/ai)
- Tom Johnson, I'd Rather Be Writing: [All about skills](https://idratherbewriting.com/blog/all-about-skills-intro)
