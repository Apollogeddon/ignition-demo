## Why

<!-- The problem or the goal, and what led to this change. -->

## What changes

<!-- What a reviewer needs to know, by area. Keep what applies and delete the rest. -->

## Checklist

<!-- Tick what applies and delete the lines that don't. The same list is in .claude/CLAUDE.md. -->

- [ ] **A module or stage input:** `variables.tf` (with a `validation` where it has rules), the inputs table in
  `cluster/README.md`, a `run` in the module's `tests/*.tftest.hcl`, and the k3s wiring,
  `k3s.example.tfvars` and `develop/config` where it applies.
- [ ] **A chart value:** the key is in the pinned chart's `values.schema.json`, and every container keeps
  `run_as_non_root`.
- [ ] **An Ignition version:** followed `/bump-ignition`, and `scripts/check-ignition-versions.sh` lists nothing.
- [ ] **A `resource.json`:** sanitised (`scripts/sanitise.py --check`), and the 8.1 event scripts regenerated if a
  gateway event, timer or message handler changed.
- [ ] **A UDT:** imported on a running develop gateway before the project was scanned.
- [ ] **A project script:** follows the Jython 2.7 rules, is listed in its `resource.json`, and has a test in
  `projects/<project>/tests`.
- [ ] **A workflow:** actionlint passes, the job table in `.github/WORKFLOWS.md` is updated, and the `changes`
  filter in `.index.yml` covers any new paths.
<!-- ignite: template -->
- [ ] **Docs:** each README changed with its mirror under `webpage/src/content/docs/`.
- [ ] **A new file:** placed in `ignite/manifest.toml` (managed, seeded, example or excluded).
- [ ] **A significant decision:** a record in `webpage/src/content/docs/decisions/`.
<!-- ignite: end -->
<!-- ignite: project
- [ ] **Docs:** the README of each folder changed.
- [ ] **A framework file** (one `ignite.toml` lists): changed here on purpose, as `ignite sync` keeps your version from now on.
- [ ] **A significant decision:** a record in `docs/decisions/`.
-->
- [ ] **Deployment:** nothing here runs `tofu apply`, `kubectl apply` or `helm upgrade`, or accepts the Ignition
  EULA, outside a test or the local develop image.

## Testing

<!-- What you ran and what it showed. `/validate` runs every check CI runs, by area. -->
