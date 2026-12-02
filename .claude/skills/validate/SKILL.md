---
name: validate
description: Run every check CI runs on this repository (OpenTofu fmt/validate/test, the scripts and their tests, the projects' ruff/basedpyright/compat/pytest for 8.1 and 8.3, actionlint, PyMarkdown, the website's Biome, type check and build, and the commit messages) and report pass/fail per area. Use before calling a change done, or when asked to validate, lint or test.
---

Run from the repository root. Run every area unless the user named some. Never stop at the first failure. End with one table, `area | check | pass/fail/skipped (why)`. Print only the failing output.

## 0. Tools

Make a temporary directory once (`SCRATCH=$(mktemp -d)`) and reuse its path: nothing below writes into the tree beyond the git-ignored caches. Shell variables don't carry between Bash calls, so set `SCRATCH` and `TF_CLI_CONFIG_FILE` in every call that needs them.

`command -v tofu uv shellcheck actionlint npx`. A missing tool marks its checks **skipped (not installed)**, never passed. If there's no `tofu`, say so: CI uses OpenTofu 1.13.1. With the user's agreement, unzip a release from `github.com/opentofu/opentofu/releases` into `$SCRATCH`.

## 1. cluster / develop (OpenTofu)

Write the Ignition provider's mirror to a CLI config in `$SCRATCH`, as `infra.yml` does, and keep `.terraform/` out of the tree:

```sh
cat >"$SCRATCH/tofurc" <<'EOF'
provider_installation {
  network_mirror {
    url     = "https://apollogeddon.github.io/ignition-tofu/providers/"
    include = ["registry.opentofu.org/apollogeddon/ignition"]
  }
  direct {
    exclude = ["registry.opentofu.org/apollogeddon/ignition"]
  }
}
EOF
export TF_CLI_CONFIG_FILE="$SCRATCH/tofurc"
tofu fmt -check -recursive cluster develop
for dir in cluster/modules/platform cluster/modules/gateway cluster/modules/resources \
           cluster/environments/k3s/infra cluster/environments/k3s/config develop/config; do
  [ -d "$dir" ] || continue  # a project made with --deploy none has only the resources module
  export TF_DATA_DIR="$SCRATCH/tfdata/${dir//\//_}"
  lock=; case "$dir" in cluster/modules/*) ;; *) lock=-lockfile=readonly ;; esac
  tofu -chdir="$dir" init -backend=false -input=false $lock >/dev/null && tofu -chdir="$dir" validate
done
# tofu test (mock providers): the three modules and the k3s infra stage
for dir in cluster/modules/platform cluster/modules/gateway cluster/modules/resources cluster/environments/k3s/infra; do
  [ -d "$dir" ] || continue
  TF_DATA_DIR="$SCRATCH/tfdata/${dir//\//_}" tofu -chdir="$dir" test
done
```

The gateway module's alert rules, with Prometheus's own promtool (needs Docker; without it, **skipped**):

```sh
for command in "check rules alerts.yaml" "test rules alerts_test.yaml"; do
  docker run --rm -v "$PWD/cluster/modules/gateway/metrics:/rules:ro" -w /rules \
    --entrypoint promtool quay.io/prometheus/prometheus:v3.8.0 $command
done
```

- The stages' `.terraform.lock.hcl` are committed: `-lockfile=readonly` keeps `init` from rewriting them. The modules' lock files are git-ignored.
- `doesn't match any of the checksums previously recorded`: a stale local module lock file. Validate a copy of `cluster/` in `$SCRATCH` without it, or ask before deleting it.
- **A registry is unreachable** (`registry.opentofu.org` or `apollogeddon.github.io`): without the registry nothing installs, so mark tofu validate/test **skipped (registry unreachable)** and keep `fmt`, which needs no providers. Without the mirror, only `resources`, `k3s/config` and `develop/config` fail. Either way, a filesystem mirror works:
  1. Somewhere with access, run `tofu providers mirror <dir>` in each stage.
  2. Copy `<dir>` over.
  3. Replace `network_mirror { url = ... }` with `filesystem_mirror { path = "<dir>" }` in the tofurc.

## 2. scripts / gateway

```sh
scripts/check-ignition-versions.sh
uv run --frozen --project projects pytest -q -p no:cacheprovider scripts/tests
(cd projects && uv run --frozen poe views && uv run --frozen poe styles)   # the scripts inside the views; the style catalog
# the named queries: the parameter checks always; the database run with DATABASE_URL (database/README.md)
uv run --no-project --with pytest --with 'psycopg[binary]' pytest -q -p no:cacheprovider database/tests
for t in scripts/tests/*_test.sh gateway/tests/*_test.sh; do bash "$t" >/dev/null || echo "FAIL $t"; done
git ls-files -z '*.sh' | xargs -0 shellcheck
git ls-files -z -- '*resource.json' | xargs -0 uv run --no-project scripts/sanitise.py --check
```

`gateway/tests/smoke.sh` needs Docker and a built image (CI's `docker / test`). Run it only when asked.

## 3. projects (both Ignition API groups)

```sh
cd projects
uv sync --frozen
uv run poe sync-check
uv run ruff format --check . && uv run ruff check .
uv run poe type && uv run poe compat && uv run poe test
export UV_PROJECT_ENVIRONMENT="${SCRATCH}/venv-81"
uv sync --frozen --no-default-groups --group dev --group ignition81
uv run --no-sync basedpyright && uv run --no-sync pytest -q
```

`poe lint` rewrites files, so the check-only ruff commands stand in for it here. `forgepy` comes from a git tag on github.com: if `uv sync` can't fetch it, reuse an existing `projects/.venv` with `--no-sync`.

## 4. ci

`actionlint` (it reads `.github/workflows/`). Not installed: **skipped**. CI has no actionlint stage, so say that a workflow change is unchecked.

## 5. docs

`uv run pymarkdown scan -r --respect-gitignore -ae .md,.mdx -e "**/CHANGELOG.md" -e "webpage/**" .`, as CI's `docs / lint` runs it: PyMarkdown, with the rules in the root `pyproject.toml`, over every Markdown file outside the site. `pymarkdown fix` with the same arguments rewrites what it can. The site's pages are linted under website.

## 6. website

CI's `website` stages, in `webpage/`, when the repository has a documentation site there (skip the area otherwise). Run them on every validation, not only when the site changed: a shared style or a README mirror breaks pages the change didn't touch.

```sh
cd webpage
npx @biomejs/biome ci .
npm run lint:md
npm run type
npm run build
```

- Run `npm ci` in `webpage/` first; everything comes from the npm registry. Don't check with other dependency versions than the lockfile's: a different Biome reports differently.
- `biome ci` checks; `npm run lint` rewrites. Fix what it reports with `npm run lint`, then check again.
- CI also runs axe on every page of the built site, and lychee on its links. Run axe when a style, colour or component changed: serve `dist/` with `npx astro preview`, then check each page in the sitemap in **both** themes (set `data-theme` on `<html>`). Dark-only and light-only contrast failures both happen.

## 7. commits

The branch's commits against Conventional Commits, as CI's `commits / lint` checks them (`scripts/commit_check.py`, the standard library only):

```sh
uv run --no-project scripts/commit_check.py --from origin/main --to HEAD
```

A header is at most 100 characters. If one fails, say which: rewording a pushed commit needs the user's go-ahead.
