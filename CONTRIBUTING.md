# Contributing to JUNS

Open an issue with the product version, OS release, expected behavior and a minimal reproduction using synthetic content. Keep account data, credentials, private URLs and personal files out of reports.

Run the following checks in the project directory using a supported Node LTS release and Python 3.15 with uv.

```sh
npm ci --ignore-scripts
node --test
python -m unittest discover -s tests
uv sync --locked
npm audit
uv audit --locked
npm pack --dry-run --ignore-scripts
```

Include a regression test for a fix. Use isolated user profiles for native host tests. Do not publish packages, register tools in another user's environment or submit paid prompts as part of tests.
