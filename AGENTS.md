# AGENTS.md

Alfred 5 workflow that searches [Power Thesaurus](https://www.powerthesaurus.org) for synonyms (`pows <word>`) and
antonyms (`powa <word>`). Instructions for anyone (person or agent) working on this repo.

## Layout

- `src/` is the workflow itself (what Alfred imports; the `.alfredworkflow` is a zip of it).
  - `info.plist`: Alfred graph. Two script filters (`pows`, `powa`) run `/usr/bin/python3 powerthesaurus.py <synonym|antonym> "$1"`.
    Enter goes to a Copy to Clipboard object (`{query}` = the item `arg`); `⌘↩` goes to Open URL (`{var:url}`, set by the item's `cmd` modifier).
  - `powerthesaurus.py`: script filter. Builds the Alfred 5 JSON, caches results (2 h) and checks GitHub for a new release (daily).
  - `api.py`: GraphQL client (`urllib`), response parsing, SSL switch.
  - `gql_queries/`, `pos.json`: the GraphQL documents sent to the API and the part-of-speech names.
  - `version`: the version (also in `info.plist` and `metadata.json`).
- `tests/`: pytest. `tests/fixtures/` holds recorded API answers (see its README).
- `scripts/build.sh` builds the workflow, `scripts/record_fixtures.py` re-records fixtures.

## Design decisions

- **No Alfred library, no third-party packages.** Alfred 5 script filters only need a JSON document, and the standard
  library covers HTTP (`urllib`). The old Alfred-Workflow 1.x was Python 2 only, and `requests` had to be vendored.
  Staying dependency-free means nothing to vendor or update, and the workflow runs on the stock `/usr/bin/python3`
  (3.9 on macOS). **Keep the code Python 3.9 compatible** (no `match`, no `X | Y` type unions).
- Arguments are passed as argv (`scriptargtype` 1, `"$1"`), not substituted into the script, so quotes in a query are safe.
- `alfred_workflow_version` (the `version` key of `info.plist`) is the running version; `src/version` is the fallback.

## Running and testing

```sh
/usr/bin/python3 -m venv .venv && .venv/bin/pip install pytest   # once; use /usr/bin/python3 to match Alfred
.venv/bin/pytest
```

The tests run `powerthesaurus.py` as a subprocess with the same argv and `alfred_*` environment variables Alfred sets,
against a local fake API (`ALFRED_PT_API_URL`), and check the JSON against Alfred 5's script filter format.
`tests/test_live.py` is the only test that touches the real API and skips when it is unreachable.

To try the script by hand, the way Alfred runs it:

```sh
cd src && alfred_workflow_cache=/tmp/pt-cache /usr/bin/python3 powerthesaurus.py synonym happy
plutil -lint info.plist
```

Never open Alfred to test; the script filter output and `plutil -lint` are the checks.

## The API

`https://api.powerthesaurus.org` (GraphQL, POST). It sits behind a firewall that refuses bursts of requests (HTTP 403 or
an `errors` entry `FIREWALL_REQUEST_FORBIDDEN`); do not hammer it. `scripts/record_fixtures.py` pauses between requests.
Do not work around a refusal; the workflow shows it as an entry in the result list.
Settings (Alfred workflow environment variables): `ALFRED_PT_SSL_VERIFICATION=False` disables certificate checks.
Test-only: `ALFRED_PT_API_URL`, `ALFRED_PT_RELEASES_URL`.

## Release

1. Bump `src/version`, `metadata.json`, and the top-level `version` in `src/info.plist` (`test_version_files_agree` checks).
2. `scripts/build.sh`; replace the old `PowerThesaurus-*.alfredworkflow` in the repo root.
3. Tag `vX.Y.Z` and publish a GitHub release with the file (the update check reads the latest release).
