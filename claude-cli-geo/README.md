# geo-check

The geo-check tool checks a Markdown or HTML page for answer-engine (AEO) and generative-engine (GEO) readiness, and tests whether the page covers a **query fan-out** set of 5 branded and 5 non-branded queries.

It works in two modes:

| Mode | What runs | Needs an API key |
|---|---|---|
| `--mode static` (default) | Rule-based checks, a templated fan-out, and lexical coverage matching | No |
| `--mode llm` | The same rules, plus Claude generates the fan-out, judges by meaning whether the page answers each query, and adds qualitative findings | Yes |

If the Claude step fails, the tool prints the error and falls back to static results.

## Setup and usage

```bash
pip install -r requirements.txt           # only needed for --mode llm
export ANTHROPIC_API_KEY="your-key"       # only needed for --mode llm

python geo_check.py sample_page.md --brand "Acme Notes" --topic "create notes with an API"
python geo_check.py sample_page.html --brand "Acme Notes" --mode llm
python geo_check.py page.md --brand "Acme Notes" --json --out report.json
```

Options: 
* `--topic` (task or concept phrase for non-branded queries; default is derived from the H1)
* `--model` - Claude model you want to use
* `--max-age-months` (default 12)
* `--today YYYY-MM-DD` (repeatable runs)
* `--json` - report format
* `--out` - name of the json report

The default model is set in `geo_check.py`. Check the [Claude docs](https://platform.claude.com/docs/en/models/overview) for current model names. If any finding results in an error, the exit code returned is `1`.

## Query fan-out

Google describes query fan-out as a set of concurrent, related queries a model generates to fetch more results for one user question. This tool uses the idea to **test coverage** and check whether the page answers the related questions a generative system might ask.

- **Static:** 5 branded templates (for example "what is {brand}", "{brand} vs alternatives") and 5 non-branded templates (for example "how to {topic}", "{topic} common errors and fixes"). Coverage is the share of query terms found in the best-matching section.
- **LLM:** Claude writes the 10 queries from the page excerpt (branded ones must contain the brand, non-branded must not; invalid ones are replaced with templates) and judges each as answered, partial, or missing, with a quote as evidence.

Note: Do **not** use the output to publish a separate page per query. Google's guide says doing that to manipulate results violates its scaled content abuse policy.

## Rules and where they come from

| Check | Source |
|---|---|
| One H1, no skipped heading levels, descriptive headings | Google, Ahrefs |
| Question-style headings with the answer up front (60 words or fewer) | Ahrefs |
| Brand defined in the first 150 words and named in the title or H1 | Ahrefs |
| Paragraphs over 80 words, lists or tables on long pages | Ahrefs, Google |
| Concrete facts and figures present | Ahrefs |
| Update date present, and not older than `--max-age-months` | Google, Ahrefs |
| Vague link text, images without alt text | Google |
| Stock or promotional phrasing that signals commodity content | Google |
| HTML only: `noindex`, `nosnippet`, or `max-snippet:0`; missing title, description, canonical | Google |

## Not checked on purpose

Google's guide says Search does not need or use llms.txt files, special AI markup, or content chunking, that rewriting for AI is unnecessary, and that seeking inauthentic mentions is not effective. Structured data is reported as information only. Ahrefs' off-page tactics (earning mentions, YouTube and Reddit presence, tracking AI visibility with Brand Radar) can't be checked from one page file.

## Limitations

- These are heuristics from two sources, not ranking factors or guarantees. Google's guide treats AEO and GEO as part of SEO, and the Ahrefs data is vendor research.
- Static coverage is lexical and misses synonyms. Static fan-out queries are templated and can read awkwardly if `--topic` is vague.
- Whether content has a unique, experience-based point of view is a judgment the static rules can't make; only the LLM mode attempts it, and it can be wrong.
- Line numbers are reported for Markdown only. The checks look at one page, not the whole site.

## Calibration notes

> Fill this in after running the tool on real pages. Keep it to what you observed.

| Question | Observation |
|---|---|
| Pages reviewed (and why) | |
| Fan-out gaps that were real content gaps | |
| Fan-out gaps that were false alarms (synonyms, templated queries) | |
| Where LLM mode disagreed with static mode | |
| Findings you would not act on, and why | |
| Where human judgment decided the outcome | |
