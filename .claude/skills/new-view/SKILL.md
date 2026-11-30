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

   It writes `views/Page/<Name>/view.json` (an `Hmi/Page` root with a title and an `Hmi/Panel`, and `view.custom.data` bound to `now(30000)` with a transform that returns `<project>.<module>.get<Module>()`), its resource.json, and the page in `page-config/config.json`.
3. **Build it out** in the Designer on the develop stack, or by editing view.json, by `projects/README.md` (Design principles, How views are built):
   - Grey for normal, colour only for alarms and abnormal values, with the priority's name beside its colour. Equipment states by fill (`Hmi/State/On`, `Hmi/State/Off`), not green and red.
   - Components bind to parts of `view.custom.data`, not to their own queries or scripts; the module returns each value already formatted, with its style class.
   - Reuse `library`'s components (`Hmi/AnalogIndicator`, `Hmi/AlarmCounts`) and name `Hmi/*` classes from `projects/library/README.md`. A new reusable piece goes in `library` as a view with parameters, and a new class in that README's catalog (`poe styles` checks it).
   - A transform stays one `return <module>.<function>(...)`: logic belongs in the module, where it's tested.
   - A gap, height or border can't live in a style class (the gateway drops them): set a layout gap inline, and anything else in `library`'s `stylesheet.css` under the class's name.
   - Editing view.json in an editor: if the develop gateway doesn't pick the change up, restart it (`docker compose -f develop/docker-compose.yml restart gateway`).
4. **Check:**
   - `uv run poe views` (in `projects/`): the scripts inside the view, through pyflakes and the Jython checks; it warns about a transform that does more than one call.
   - On a running gateway, `scripts/perspective_check.py` opens every page and fails on a binding with a quality overlay or a page that doesn't connect (`develop/README.md`, The loop).
   - `scripts/sanitise.py --check` on the resource.json the Designer rewrote (the git filter does this on staging).
5. **Link it** from the `Shell/Header` view's navigation: copy the `Overview` link, with its URL and the `Hmi/NavActive` expression on `{page.props.path}`.
