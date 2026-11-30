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

   It writes `views/Page/<Name>/view.json` (an `Hmi/Page` root whose `Skin/*` class follows `session.custom.skin`, with a title and an `Hmi/Panel`, and `view.custom.data` bound to `now(30000)` with a transform that returns `<project>.<module>.get<Module>()`), its resource.json, and the page in `page-config/config.json`.
3. **Pick the look** (`projects/README.md`, Two looks): the project's default, `custom.skin` in `session-props/props.json`, suits most pages. A screen an operator runs the process from is HMI; a dashboard, report or analytics page for people who don't run it can be web. A page that's always web names `Skin/Web` on its root instead of the binding.
4. **Build it out** in the Designer on the develop stack, or by editing view.json, by `projects/README.md` (Design principles, How views are built):
   - HMI: grey for normal, colour only for alarms and abnormal values, with the priority's name beside its colour; equipment states by fill (`Hmi/State/On`, `Hmi/State/Off`), not green and red. Web: colour for identity and category, still never decoration, and the alarm colours only for alarms.
   - Colours are names, so the page works in both looks: `var(--ui-line)` in a style, a binding to `{session.custom.palette.uiLine}` on a component's own colour property (chart pens, gauge arcs, tanks), and `colour(name, skin)` in the module, with the data binding an expression structure that includes `{session.custom.skin}`. A project's own colours go in its palette dict and in the stylesheet for both skins.
   - Components bind to parts of `view.custom.data`, not to their own queries or scripts; the module returns each value already formatted, with its style class.
   - Reuse `library`'s components (`Hmi/AnalogIndicator`, `Hmi/AlarmCounts`) and name `Hmi/*` classes from `projects/library/README.md`. A new reusable piece goes in `library` as a view with parameters, and a new class in that README's catalog (`poe styles` checks it).
   - A transform stays one `return <module>.<function>(...)`: logic belongs in the module, where it's tested.
   - A gap, height or border can't live in a style class (the gateway drops them): set a layout gap inline, and anything else in `library`'s `stylesheet.css` under the class's name.
   - Editing view.json in an editor: if the develop gateway doesn't pick the change up, restart it (`docker compose -f develop/docker-compose.yml restart gateway`).
5. **Check:**
   - `uv run poe views` (in `projects/`): the scripts inside the view, through pyflakes and the Jython checks; it warns about a transform that does more than one call.
   - On a running gateway, `scripts/perspective_check.py` opens every page (set `session.custom.skin` to `web` in the session props, or click a look switch, to check the other look) and fails on a binding with a quality overlay or a page that doesn't connect (`develop/README.md`, The loop).
   - `scripts/sanitise.py --check` on the resource.json the Designer rewrote (the git filter does this on staging).
6. **Link it** from the `Shell/Header` view's navigation: copy the `Overview` link, with its URL and the `Hmi/NavActive` expression on `{page.props.path}`.
