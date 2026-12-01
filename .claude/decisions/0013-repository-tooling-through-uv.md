# 0013: The repository's own tooling through uv, not npm

**Status:** Accepted

## Context

The repository root had a `package.json` for three development tools: lefthook (git hooks), commitlint (Conventional Commits) and markdownlint-cli2 (Markdown). Everything else at the root, the projects' checks, the scripts and the `ignite` CLI, already ran through uv. So a project made from the template needed Node and npm only for its git hooks and Markdown lint, and CI set up Node twice for those two jobs. A project from `ignite init` has no documentation site, so Node served it nothing else.

## Decision

The root's tooling runs through uv. The root `pyproject.toml` pins it, with `uv.lock`:

- **Git hooks:** lefthook, from PyPI: the same binary, at the same version. `uv run lefthook install` replaces `npm ci`.
- **Commit messages:** `scripts/commit_check.py`, on the standard library only. It checks what `@commitlint/config-conventional` did: the type, an optional scope, the subject's case and full stop, 100-character lines, and the blank line after the header. It's used in the commit-msg hook and CI's `commits / lint`.
- **Markdown outside the site:** PyMarkdown (`pymarkdownlnt`), with markdownlint's rule IDs, configured in `[tool.pymarkdown]`. It runs in CI's `docs / lint`.

The documentation site in `webpage/` keeps npm, as Astro needs Node, and its pages keep markdownlint-cli2, as one of its own packages, with every rule it ran before (`website / lint (markdown)`).

## Consequences

- **A project needs uv, git and Docker to develop, and no Node.** `ignite doctor` no longer checks for Node.
- **Two Markdown rules are off outside the site.** PyMarkdown counts an HTML comment as a block where markdownlint ignores it, so ignite's section markers, which are HTML comments, would trip the blank-line rules for lists and headings (MD022, MD032). Every other rule markdownlint ran still runs.
- **The commit check is ours to keep.** It's about 100 lines with its own tests, and it changes only if the convention does.
- **Dependabot** updates the root through its uv ecosystem, as `chore(deps)`.

## Alternatives considered

- **Keep npm at the root:** two toolchains for three development tools, and Node on every developer's machine for a git hook.
- **commitizen (`cz check`):** a larger dependency, and its checks differ from config-conventional's (it doesn't check the subject's case or line lengths). A small script matches the rules we had exactly.
- **markdownlint through the nodejs-wheel package from PyPI:** markdownlint's own rules, without a system Node, but still Node underneath, fetched by npx at run time.
- **Blank lines around ignite's markers, to keep MD022 and MD032:** it splits tight lists and changes how they render, in the files ignite copies to every project.
