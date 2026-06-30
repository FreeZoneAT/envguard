# envguard

**Catch `.env` drift before it breaks your build.** A zero-dependency Python 3
CLI that compares a committed template (`.env.example`) against a real `.env`
and fails CI when a key is missing, empty, or unexpected.

No pip install, no third-party packages — a single file you can drop into any
repo. Runs on Python 3.8+.

## The problem it solves

A teammate adds `STRIPE_KEY` to `.env.example` but the deploy box never gets
it. The app boots, then 500s in production the first time that code path runs.
`envguard` turns that silent drift into a loud, early CI failure.

## Usage

```bash
# Defaults: .env.example vs .env
python3 envguard.py check

# Custom paths
python3 envguard.py check --example .env.sample --env .env.local

# Also fail on keys present in .env but missing from the template
python3 envguard.py check --strict

# Machine-readable output
python3 envguard.py check --json
```

### Example output

```
envguard: .env.example -> .env
  ✗ missing (in template, absent from env):
      - DEBUG
      - PLAIN
  ✗ empty (present but no value):
      - API_KEY
  ! extra (in env, not in template):
      - EXTRA
```

## Exit codes

| Code | Meaning |
|------|---------|
| `0`  | No drift (no missing, no empty; extras only fail under `--strict`) |
| `1`  | Drift found |
| `2`  | A file could not be read |

## Gate your CI

```yaml
# .github/workflows/env-check.yml
name: env-check
on: [push, pull_request]
jobs:
  envguard:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.x" }
      # Build the .env your pipeline expects, then verify it has every key.
      - run: cp .env.example .env   # or generate it from your secrets store
      - run: python3 envguard.py check
```

## Parsing rules

`envguard` reads `.env` the way most loaders do:

- `KEY=value` pairs; everything after the **first** `=` is the value.
- Blank lines and `# comment` lines are ignored.
- A leading `export ` is stripped (`export KEY=value`).
- Quoted values keep their contents verbatim, including `#`
  (`KEY="a # b"` → `a # b`).
- Unquoted values drop an inline ` # comment` (space-hash).
- Last occurrence of a key wins.

## Tests

```bash
python3 -m unittest test_envguard -v   # 18 tests, no dependencies
```

## License

MIT
