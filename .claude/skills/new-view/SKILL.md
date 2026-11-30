---
name: new-view
description: Add a Perspective page view to an Ignition project, bound to a script module and mapped to a URL, the way the template builds views. Use when asked to add a page, screen or view to the application.
---

1. **The data first:** a view's data is one call into a script module. Add the module, or the function in an existing one, with `/new-script`.
2. **Scaffold the view** from `projects/`:

   ```sh
   cd projects
   uv run poe scaffold view <project> Page/<Name> --url /<path> --module <module>
   ```

   It writes `views/Page/<Name>/view.json` (a `Layout/Page` flex root, and `view.custom.data` bound to `now(30000)` with a transform that returns `<project>.<module>.get<Module>()`), its resource.json, and the page in `page-config/config.json`.
3. **Build it out** in the Designer on the develop stack (the project folders are mounted live), or by editing view.json:
   - Components bind to parts of `view.custom.data` (property bindings such as `{view.custom.data.title}`), not to their own queries or scripts.
   - Style with the `library` project's classes (`Card`, `Kpi/*`, `Section/*`, `Text/*`, ...), not inline styles.
   - A transform stays one `return <module>.<function>(...)`: logic belongs in the module, where it's tested.
4. **Check:**
   - `uv run poe views` (in `projects/`): the scripts inside the view, through pyflakes and the Jython checks; it warns about a transform that does more than one call.
   - On a running gateway, `scripts/perspective_check.py` opens every page and fails on a binding with a quality overlay or a page that doesn't connect (`develop/README.md`, The loop).
   - `scripts/sanitise.py --check` on the resource.json the Designer rewrote (the git filter does this on staging).
5. A link to the page from the header goes in the `Shell/Header` view, if the project has one.
