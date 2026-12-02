# shwetashetye.com

Hugo site using the [Archie](https://github.com/athul/archie) theme, deployed on Netlify.

## Local

```sh
git submodule update --init   # fetch the theme
hugo server --renderToMemory  # preview at http://localhost:1313
bash scripts/build.sh         # Vale + build, same as Netlify
npm install && npx playwright test   # end-to-end tests against ./public
```

## How it fits together

- `content/`: all pages, plain Markdown (no theme-specific shortcodes, so the theme can be swapped).
- `scripts/build.sh`: runs Vale, writes `data/health.json`, then builds. Netlify runs it on every deploy (see `netlify.toml`); Vale errors stop the deploy.
- `layouts/index.llms.txt` and `layouts/index.health.json`: generate `/llms.txt` and `/health.json`.
- `layouts/_default/status.html`: the `/status/` page.
- `.github/workflows/checks.yml`: Vale, build and Playwright on every pull request.
