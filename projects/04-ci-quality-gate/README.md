# 04 · Quality gate in CI

**Modeled on:** dbt CI, GX checkpoints in GitHub Actions, lakeFS pre-merge hooks.

**Idea:** data changes are reviewed like code. A pull request that touches a contract or sample data must pass the gate; known-bad data must be blocked.

## Run it
```bash
make demo        # healthy batch passes, broken batch exits 1
```
See `.github/workflows/ci.yml`: the `quality-gate` job asserts both outcomes and uploads the JSON reports as build artifacts.

## Exercises
1. Post the gate summary as a pull request comment.
2. Run the gate on a lakeFS or DVC branch and only merge to `main` on pass.
3. Add a CODEOWNERS file so contract changes require the steward's review.
