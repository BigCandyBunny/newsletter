# Gate targets — newsletter.
#
# `check` is THE gate: ci.yml runs it, and so does the `guard.py ci` pre-push
# hook via [ci] gate in .claude/guard.toml. One list, two callers.
#
# --frozen everywhere, matching CI's `uv sync --frozen --extra dev`.
.PHONY: check test

check: test

# --- the gate's parts ------------------------------------------------------

test:
	uv run --frozen pytest

# No `fmt`/`lint`/`typecheck` targets: this repo has no ruff or pyright
# configured today. A gate of `test` alone is honest — bolting on tooling
# that was never run here would just add unconfigured findings, not signal.
