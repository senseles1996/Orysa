# Working on Orysa

Follow the [Orysa product cycle](docs/ORYSA_PRODUCT_PROMPTS.md) for product work. Use the relevant journeys for focused fixes. For a full audit, report coverage and evidence for each journey. Keep release authority scoped to the current request.

Use [gstack](https://github.com/garrytan/gstack) for engineering reviews and mobile web checks. It is a development-only Git submodule. The gitlink pins the release. Update it in a reviewed change and rerun setup after changing the pin or moving the checkout.

- Check `tools/gstack status`. On a fresh checkout with Git, Bash and Bun 1.4.2 or newer, run `tools/gstack setup` once. This fetches the pinned source and builds the local Codex skills. If setup is unavailable, continue with the relevant Orysa checks and report the gap.
- Start Codex with `tools/gstack run codex` or prefix individual gstack commands with `tools/gstack run`. This keeps state in the worktree's Git directory, disables telemetry and external model reviews, and prefers the local install. In an existing session read the corresponding `.agents/skills/gstack-<name>/SKILL.md` if the skill list has not refreshed.
- For substantial changes use `$plan-eng-review`. Before merging, use `$review` on the diff against the PR base and inspect any test or CI edits with `tools/gstack gate-diff origin/main`. Use `$test-audit` for coverage gaps.
- For UI work use `$browse` against a local fixture. Provide Chromium via `GSTACK_CHROMIUM_PATH` or run `tools/gstack run .claude/skills/gstack/bin/gstack-browser-ensure` for first-use setup. Try `tools/gstack browse device "iPhone 13"`, visit the local URL, check visible controls and console errors, then `tools/gstack browse stop`.
- Use `$design-motion` for transitions and `$ios-qa` on a Mac with the simulator. Distinguish browser emulation from device tests.
- Keep the relevant Orysa tests and GitHub checks. The local mobile suite runs with `python3 scripts/decode_assets.py` followed by `python3 e2e/cloud_ui.py local --output /tmp/orysa-review` with Playwright and Chromium installed. Use disposable test data.

Keep browser profiles, generated skills and credentials out of Git. Pushing to `main` triggers the Docker and Railway release workflow. Running gstack does not grant permission to merge or deploy.
