---
title: Projects
description: Ignition projects kept as files, with tested scripts and clean diffs.
---

Each folder in `projects/` is one Ignition project, and this page covers how they are kept as files and how their scripts are checked. `src/` holds exactly the files the gateway and the Designer read and write, so the repository is the project.

| Project | Role |
| --- | --- |
| `library` | Inheritable: shared scripts (`library.*`), style classes, views and UDT definitions |
| `project` | The application; `project.json` names `library` as its parent |

## Design principles

The screens come in [two looks](#two-looks) on the same views. The HMI look, the default, follows the high-performance HMI practice of [ISA-101](https://www.isa.org/standards-and-publications/isa-standards/isa-101-standards): an operator should see what is abnormal before anything else. The web look is a dashboard for people who follow the process but don't run it. The `library` project's `Hmi/*` style classes and components ([`projects/library/README.md`](https://github.com/apollogeddon/ignition-demo/blob/main/projects/library/README.md)) build in both.

The HMI look, for the screens an operator runs the process from:

- **Grey for normal, colour for abnormal.** Backgrounds, panels, equipment and text are neutral greys. Saturated colour is kept for alarms and abnormal values, so it always means something. Running and stopped equipment differ by fill (`Hmi/State/On` is solid, `Hmi/State/Off` an outline), not by green and red.
- **Muted colour for identity, never for state.** Low-saturation hues may say *what* something is: a process medium (water steel blue, air lavender, dosing sage on pipes and tanks), an area or a trend pen. None may come close to an alarm colour, and none changes with the process's state.
- **An abnormal value gets an indicator, not a fill.** A value outside its normal range is dark and bold with a bar in its priority's colour beside it (`Hmi/Abnormal`). Solid priority colour is for the alarm summary and the unacknowledged rows of the alarm list.
- **Calm by default.** No gradients, shadows, animation or decorative icons; flat panels and a consistent grid.

The web look, for dashboards, reports and analytics (managers, maintenance planning, a customer portal):

- **White cards on slate under a navy header,** rounded and lightly shadowed, larger titles.
- **Colour for identity and category,** saturated: an area, a medium, a trend pen. Running and stopped may be green and grey, with their label.
- **Still not decoration:** each colour means one thing, and the alarm priority colours mean only alarms.

Both looks:

- **Alarm priority, coded twice.** The four priorities have one colour each everywhere, in both looks (`Hmi/Alarm/Critical`, `High`, `Medium`, `Low`), always shown with the priority's name or a count. Colour is never the only cue, for colour-blind operators and for print.
- **Values with context.** An analog value comes with its units and its normal range (`Hmi/AnalogIndicator`): the operator sees where it sits, not only the number. A trend beats a single reading where the direction matters.
- **A hierarchy of displays.** Level 1 is an overview of the whole system (`Page/Home`), level 2 an area or unit, level 3 a piece of equipment (often a popup), level 4 diagnostics. Navigation is in the same place on every page (`Shell/Header`), with the active alarm counts beside it.
- **Readable at a distance:** 13px and up, with at least 4.5:1 contrast.
- **Works on a phone, too.** Panels wrap rather than shrink, and the header keeps its links and its active alarms (the stylesheet's media queries).

Perspective, so screens stay fast:

- **One fetch per view.** A view's data comes from one call into a script module, into a view custom property, on a sensible rate (`now(5000)` for live values, `now(30000)` or slower for lists). Components bind to parts of it.
- **Tag bindings for what changes by the second.** A live value or state binds straight to its tag; anything computed comes from the module.
- **No queries in components, no logic in bindings.** A transform is one `return <project>.<module>.<function>(...)` (`uv run poe views` warns otherwise).

Scripts:

- **Shape data, don't render it.** A module returns plain dicts and lists, down to the text and the style class each value takes, so the view decides nothing and a test covers it.
- **Thin events.** Gateway events, timers and message handlers call one function in a module.
- **Fail at the edge.** Catch `(Exception, Throwable)` where the gateway calls in, log it, and show an unknown value (`—`) rather than a stale or made-up one.

## How views are built

Every page follows one pattern, which `uv run poe scaffold view` lays out:

- **Pages and docks.** `com.inductiveautomation.perspective/page-config/config.json` maps each URL to a page view, and declares the shared top dock, `Shell/Header`, that every page shows. Add a page's link there.
- **A page.** The root is an `ia.container.flex` with the `Hmi/Page` class, holding a title (`Hmi/PageTitle`) and panels (`Hmi/Panel` with an `Hmi/PanelTitle`). Panels sit in a row that wraps, so they stack on a narrow screen.
- **Data.** The page's data sits in a view custom property bound to an expression that ticks (`now(5000)`) with a script transform that makes one call, `return project.<module>.get<Name>()`. Components bind to parts of it, such as `{view.custom.home.alarms.text}`.
- **Components.** Reusable pieces are views with parameters in the `library` project, embedded with an Embedded View or repeated with a Flex Repeater: `Hmi/AnalogIndicator` for a value with its range, `Hmi/AlarmCounts` for alarm counts by priority. A new one goes there too, so every project can use it.
- **Style.** Components name `Hmi/*` classes rather than carry styles. Inline styles are kept to layout gaps and colours that come from data, and a colour is a name that follows the look ([Two looks](#two-looks)), never a literal. The gateway drops what a class can't hold (`gap`, `height`, the `border` shorthand, CSS variables), so the stylesheet (`library`'s `stylesheet.css`) holds those, keyed on the same class names.
- **Messages and writes.** A page-scoped message (`system.perspective.sendMessage`) links a selection to a detail panel on the same page; a session-scoped one refreshes other tabs. Writes go through the gateway, with `system.util.sendRequest` and a gateway message handler that validates them.
- **Popups.** Equipment detail (level 3) opens as a popup view, with the equipment's id and tag path as parameters.
- **8.1 and 8.3.** Views, style classes and scripts are the same files on both lines. Only the gateway events differ: 8.1 keeps them in `ignition/event-scripts/data.bin`, built from the 8.3 files by `scripts/generate-event-scripts.sh`.

## Two looks

Every view works in both looks. A project picks its default in `com.inductiveautomation.perspective/session-props/props.json`, as `custom.skin`: `hmi` or `web`. A page that's always one look names it on its root, as `Hmi/Page Skin/Web`, rather than binding it.

- **Choosing.** HMI for the screens an operator runs the process from: control room, panel PCs, alarm handling. Web for the people who follow the process but don't run it: KPIs, analytics, reports. An application can have both, a web page per area for managers beside the operators' HMI.
- **The look is a class on the root.** Every top-level view (a page, a popup, a dock) binds its root's classes to `"Hmi/Page " + if({session.custom.skin} = "web", "Skin/Web", "Skin/Hmi")`; an embedded view takes its page's. `library`'s stylesheet restyles the `Hmi/*` classes under `.psc-Skin\/Web`, and a project's stylesheet section does the same for its own classes.
- **A colour is a name.** One that differs between the looks is never written as a literal:
  - in a style (a style class, `props.style`, a table's `headerStyle` or row styles), the CSS variable, `var(--ui-line)`;
  - in a component's own colour property (a chart's pens and axes, a gauge's arc, a tank, pipes, an LED display, a table's row highlight), which can't read CSS, a binding to `{session.custom.palette.uiLine}`;
  - from a script, by the skin: the view's data binding is an expression structure with `skin: {session.custom.skin}`, so it reruns when the look changes, and the module calls `colour(name, skin)`.
- **Where the colours are.** `library.skin` holds the shared ones (`uiText`, `uiStrong`, `uiMuted`, `uiSubtle`, `uiIcon`, `uiLine`, `uiLineFaint`, `uiSurface`, `uiSurfaceAlt`, `uiHighlight`), each an HMI and a web value. A project adds its own as a dict passed to `library.skin.palette` (the Waterworks example's `project.skin`: its areas, media, heat scale and alarm rows). The stylesheet defines the same values as variables under `Skin/Hmi` and `Skin/Web`, and the tests check they match. The session binds `custom.palette` to the project's `palette(skin)`.
- **What doesn't change** is everything but the look: the layout, the data, the alarm priorities' colours, states shown by fill and text, and the scripts.

The Waterworks example in each look, the same views a click apart:

![The Overview page in the HMI look: grey panels, muted area colours, alarm counts by priority in the header](../../../assets/screens/look-hmi-overview.webp)

![The Overview page in the web look: white rounded cards on slate under a navy header, saturated area colours](../../../assets/screens/look-web-overview.webp)

![The Plant page in the HMI look: grey equipment, steel-blue water and an orange indicator on the faulted equipment's alarm](../../../assets/screens/look-hmi-plant.webp)

![The Plant page in the web look: green running pumps, blue water and red faults](../../../assets/screens/look-web-plant.webp)

## The demo application

`project` is a small Perspective application over the [database](../database/)'s assets, at `/data/perspective/client/project`. A docked header (`Shell/Header`) links its six pages, with the active alarm count on Alarms, and shows the active alarms by priority, the time and the gateway's Ignition release. A switch at its far right shows every page in either of the [two looks](#two-looks), the HMI look (the default) or the web look: the same views, classes and scripts. Everything it shows is live: a gateway timer runs a model of the plant on the assets' tags (see [The live process](#the-live-process)):

| Page | View | Shows |
| --- | --- | --- |
| `/` Overview | `Page/Overview` | KPI cards (assets, online, offline, pumped flow, last event), pumped flow per area over the last 72 hours (Time Series Chart), assets per area (Pie Chart), a card per area, and the selected area's assets |
| `/plant` Plant | `Page/Plant` | A process schematic from the intake well to the transfer pumps: tanks, pumps, blowers, the contact tank and its valve, bound to the asset tags and joined by pipes that colour while their stage flows; each symbol opens the equipment popup (`Popup/Equipment`), with a live gauge and Start or Stop |
| `/analytics` Analytics | `Page/Analytics` | Gauges for availability, intake against capacity and reservoir level, the plant's output over the last day, hourly delivered volume against reservoir level (XY Chart), the tanks' level history over the last hour (tag history), a day-by-hour heatmap of intake flow, and each area's load |
| `/assets` Assets | `Page/Assets` | Every asset with its status and latest reading; the selected asset's trend, recent events, and Acknowledge and Log note actions |
| `/events` Events | `Page/Events` | Counts by kind and the event log, newest first |
| `/alarms` Alarms | `Page/Alarms` | Counts of active, unacknowledged and high-priority alarms, and a Tab Container with the Alarm Status Table (acknowledge here) and the Alarm Journal Table, restyled by the `Alarm/Table` class and as cards on phones |

The views use only built-in components, styled by the `library` project's style classes (`Card`, `Kpi/*`, `Pill/*`, `Shell/*`, ...); the `Cells/Pill` view draws a status or event kind as a coloured pill inside tables. Every binding is one call into a script module, which shapes the named queries' rows and is unit-tested:

| Module | Does |
| --- | --- |
| `project.overview` | The Overview's KPIs, area cards, pie data and flow trend |
| `project.plant` | The schematic's symbol states, readings and pipe colours, and the equipment popup |
| `project.analytics` | The Analytics page's gauges, chart, heatmap and area load |
| `project.assets` | The asset table and the asset detail panel |
| `project.events` | Validates and records events, and lists them |
| `project.process` | The plant model the process timer runs on the tags, and the popup's Start and Stop |
| `project.alarms` | Counts the assets' alarms for the Alarms page and the header |

The message flows:

- **Select an area.** An area card on the Overview sends the `areaSelected` page message (`system.perspective.sendMessage`); the area panel's handler sets the view's selected area and refreshes its table.
- **Select an asset.** A row of the Assets table sends `assetSelected`; the detail panel's handler loads that asset.
- **Acknowledge or log a note.** The detail panel's buttons call `project.events.send`, which asks the `recordEvent` gateway message handler (`system.util.sendRequest`). The handler, `ignition/message/recordEvent/handleMessage.py`, calls `project.events.handle`: it validates the request, inserts the row with the `events/insert` named query and answers `{ok, text}`, which the panel shows. The panel then refreshes and sends the `eventRecorded` session message, which refreshes the Events and Plant pages in any other tab of the session.
- **Open equipment.** A symbol on the Plant page opens the equipment popup, whose Acknowledge button records an event the same way.

The named queries (`assets/list`, `assets/status`, `readings/flowByArea`, `readings/hourly`, `readings/asset`, `readings/insert`, `events/list`, `events/insert`) are plain SQL on the `demo` connection, the same on 8.1 and 8.3. The data comes from `database/init`, which PostgreSQL only runs when the database volume is created: after pulling a change to it, reset the develop stack with `docker compose -f develop/docker-compose.yml down -v`.

## The live process

The assets are UDT instances, `[default]Assets/<area>/<asset>`, which the startup event creates from the database's assets. Every equipment UDT (`library/src/udts`) has the same interface: `value`, the reading in the asset's unit, and for a pump, blower or mixer a `motor` (`running`, `fault`, `speed` and `cmdRun`, the operator's command) and `state`, an expression tag giving `running`, `stopped` or `faulted`.

- **The process timer.** The project's `process` gateway timer event (`ignition/timer/process`) calls `project.process.tick()` every five seconds. It reads every instance, steps the model (`step()`, pure and unit-tested) and writes the results:
  - the intake pumps draw from the well, harder the fuller it is, while the river refills it;
  - the outlet valve throttles as the reservoir fills, and the transfer pumps follow the network's daily demand;
  - a running motor trips now and then and is back in service 15 minutes later, unless an operator starts it sooner.
- **Records.** Each trip, reset, start and stop becomes a status event, and every five minutes each asset's reading is appended to `asset_reading`, so the charts over the seeded 72 hours keep growing.
- **Control.** The equipment popup's Start or Stop writes the motor's `cmdRun` (`project.process.command`); Start also clears a trip. The next tick applies it.
- **Alarms.** The UDTs carry them: a motor fault, and a tank's high (above 90%) and low (below 15%) level, each acknowledged by hand. The Alarms page shows them, and the `demo` alarm journal stores them in PostgreSQL. On 8.1 a new gateway's seeded journal starts at its second start (see [Develop](../develop/)).
- **History.** The `value` and `motor/running` members are stored by the `demo` SQL historian: 8.1 creates one for each database connection, and on 8.3 the [cluster's resources module](../cluster/) configures it. `library.history.averages` queries it on either line.

## How the Waterworks views are built

The example applies the pattern above ([How views are built](#how-views-are-built)) at full size:

- **Pages and docks.** `com.inductiveautomation.perspective/page-config/config.json` maps each URL to a page view and declares one shared top dock, `Shell/Header`, which every page shows. Its `ia.navigation.link`s take the `Shell/NavActive` class from an expression on `{page.props.path}`.
- **Custom properties fetch.** A page view's root is an `ia.container.flex` with the `Layout/Page` class, its sections nested flex containers with the `Card` class. The page's data sits in view custom properties, such as `view.custom.plant`, each bound to an expression that ticks (`now(15000)`) with a script transform that makes one call: `return project.plant.getPlant()`. Components only bind to parts of them, with property and expression bindings such as `{view.custom.plant.slots.intake1.state}`.
- **Script modules and named queries.** Each page has a module in `ignition/script-python/project/<module>/code.py`. It runs named queries through `library.db.namedQuery` and shapes the rows into plain dictionaries and lists, down to the text, symbol states and colours the view shows, so the view holds no logic and the shaping is unit-tested in `project/tests` with the `system.*` mocks in `conftest.py`. A named query is `ignition/named-query/<group>/<name>/query.sql` plus its `resource.json`, on the `demo` connection; the readings queries cover the 72 hours up to the latest reading.
- **Style classes.** Components name the `library` project's `Hmi/*` classes (`Hmi/Page`, `Hmi/Panel`, `Hmi/PanelTitle`, `Hmi/Muted`, `Hmi/Header`, ...), plus the example's own for what's specific to it (`Kpi/*`, `Pill/*`, `Plant/*`, `Heat/*`, `Progress/*`), rather than carry styles. The example's classes are in the HMI look, and the stylesheet gives each its web look under `Skin/Web`; inline styles are kept to layout gaps and colours that come from data, such as an area's swatch or a heatmap cell. The gateway drops what a class can't hold as a plain property (CSS variables, `filter`, the `border` shorthand), so `library`'s `stylesheet.css`, Perspective's advanced stylesheet, holds the rules that need them: the symbols' running colours and their hover glow, on `.psc-Plant\/Equipment`.
- **Small screens.** A class can't restyle its children, so the stylesheet's media queries also hold the layout below desktop width. They key on layout classes that carry no style of their own (`Layout/Kpis`, `Layout/Row`, `Layout/ChartRow`, `Layout/CardHead`, `Layout/Gauges`, `Shell/Links`, `Plant/Canvas`, `Plant/GaugeRow`). The stylesheet also restyles the alarm tables' inner toolbar, header and rows through `Alarm/Table`, as a class can't reach them.
  - **Up to 1240px:** the Plant schematic's three stages wrap, scaled to 82%. It's one coordinate container per stage, with each pipe ending at its stage's edge, so on desktop the stages join into one diagram.
  - **Up to 1200px:** KPI rows wrap, four cards two by two and five three over two.
  - **Up to 1100px:** the header's clock is hidden, and heatmap cells drop their numbers.
  - **Up to 640px:**
    - rows stack, KPI cards go two to a row without icons, and a card's legend or button goes below its title;
    - gauges take the full width;
    - the schematic shows one stage per row;
    - the equipment popup fits the screen;
    - the header keeps only the page links.

  A container's position is an inline style, so these rules need `!important`.
- **Repeated cells.** A Flex Repeater draws one small view per item of a list: `Cells/HeatRow` and `Cells/HeatCell` make the heatmap, `Cells/AreaLoad` an area's load bar. Tables draw `Cells/Pill` in their status and kind columns.
- **Messages.** View message handlers sit on a component (`scripts.messageHandlers`). `areaSelected` and `assetSelected` are page-scoped: a card or table row on the page sends one with `system.perspective.sendMessage` and a panel on the same page handles it. `eventRecorded` is session-scoped, so recording an event refreshes the Events and Plant pages in every tab of the session. Writes go through the gateway: `project.events.send` calls `system.util.sendRequest`, which the `recordEvent` gateway message handler answers.
- **Tag bindings.** The schematic's symbols and tanks bind straight to their instance's `state` and `value` tags, so they change the moment the timer writes. The popup takes the instance's path as its `tagPath` parameter and binds its gauge, reading and state indirectly, as `{path}/value` with `path` bound to `{view.params.tagPath}`.
- **Popups.** A schematic symbol's `onClick` calls `project.plant.openEquipment`, which opens the `Popup/Equipment` view with `system.perspective.openPopup`, passing `assetId` and `tagPath` as view parameters. The popup loads the asset's trend and events by `assetId`, acknowledges through `recordEvent`, and closes itself with `system.perspective.closePopup`.
- **Ignition 8.1.** Views, style classes, the stylesheet, named queries and scripts are the same files on both lines, and every component here exists in Perspective on 8.1.55 and 8.3.10. Only the gateway events, the timer and the message handlers differ: 8.1 keeps them in `ignition/event-scripts/data.bin`, which `scripts/generate-event-scripts.sh` builds from the 8.3 files, so each is written once. Tag history is queried differently too (`system.historian` on 8.3, `system.tag.queryTagHistory` on 8.1), which `library.history` hides.

The components each page uses, beyond flex containers, labels and icons:

| View | Components |
| --- | --- |
| `Page/Overview` | Time Series Chart, Pie Chart, Table, Button |
| `Page/Plant` | Coordinate Container in fixed mode, with its pipes; Cylindrical Tank; the Pump, Motor, Vessel, Valve and Sensor symbols |
| `Popup/Equipment` | Gauge, Sparkline, Button |
| `Page/Analytics` | Simple Gauge, LED Display, XY Chart (columns and a line on two axes), Time Series Chart, Flex Repeater, Embedded View; the Progress Bar is in `Cells/AreaLoad`, which a Flex Repeater draws per area |
| `Page/Assets` | Table, Time Series Chart, Text Area, Button |
| `Page/Events` | Table |

## Script conventions

Gateway scripts run on Jython 2.7, while the tooling runs them under Python with the [Ignition API stubs](https://pypi.org/project/ignition-api-stubs/). A few conventions keep both happy:

- **Packages.** Every importable script folder has an `__init__.py` re-exporting its `code.py` (`from .code import *`), and its `resource.json` lists both files. Ignition imports the package through it the same way CPython does.
- **Type comments.** Types use comments, not annotations, and type-only imports sit under `MYPY = False` / `if MYPY:` so the gateway never runs them:

  ```python
  MYPY = False
  if MYPY:
  	from typing import Any, Dict


  def summarise(
  	rows,  # type: Iterable[Dict[str, Any]]
  ):
  	# type: (...) -> List[Dict[str, Any]]
  ```

- **Imports and logging.** Import gateway functions directly (`from system.db import execQuery`) and name loggers `<system>.<project>.<module>`. Log routine progress at DEBUG and keep INFO for events worth noticing.
- **Strings.** Use `.format()`; Jython 2.7 has no f-strings. Avoid `u""` literals: the formatter removes the prefix, and on Jython that turns a unicode string into a byte string. Build non-ASCII text at run time (`library.format` does it for its em dash) and compare against `STRING_TYPES` rather than `str` (`library.seed`). A database or Perspective string is unicode on Jython, and `"{}".format()` encodes its arguments as ASCII, so join such values with `+` (`project.assets.reading`) and keep them out of log lines.
- **Both versions.** The checks run against the 8.1 and the 8.3 API stubs. Where the versions differ, a library module chooses at run time: `library.db.namedQuery` runs `execQuery` on 8.3 and `runNamedQuery` on 8.1, and `library.history.averages` queries `system.historian` on 8.3 and `system.tag.queryTagHistory` on 8.1.

## Checks

```sh
cd projects
uv sync
uv run ruff format --check . && uv run ruff check .
uv run basedpyright
uv run poe compat
uv run pytest
```

`uv sync` installs the 8.3 API stubs by default. To run the tests against the 8.1 stubs as well, use a second environment (CI runs every check against both):

```sh
UV_PROJECT_ENVIRONMENT=.venv-81 uv sync --no-default-groups --group dev --group ignition81
UV_PROJECT_ENVIRONMENT=.venv-81 uv run --no-sync pytest
```

The checks are also [poe](https://poethepoet.natn.io/) tasks, run with `uv run poe <task>`:

| Task | Runs |
| --- | --- |
| `format` | `ruff format .` |
| `lint` | `ruff check --fix .`, then `ruff format .` |
| `type` | `basedpyright` |
| `compat` | vermin and `forgepy check-jython`: the scripts must stay valid Jython 2.7 |
| `test` | `pytest`, with coverage |
| `sync-check` | `forgepy sync --check`: fails if the configs in `.forgepy/` are out of date |
| `security` | `osv-scanner scan -r .` (needs OSV-Scanner installed) |
| `views` | `scripts/view_scripts.py`: the scripts inside the views (transforms, events, message handlers, custom methods) as Perspective runs them, through pyflakes and the Jython 2.7 checks; warns about a transform that isn't one call into a script module (`--strict` fails on it) |
| `scaffold` | `scripts/scaffold.py`: starts an Ignition project, a script module (with its test), a named query or a page view, laid out to pass every check (`project`, `module`, `query`, `view`; see its `--help`) |
| `styles` | `scripts/styles.py`: checks that `library/README.md` lists every style class in `library`, and no others |
| `adopt` | `scripts/adopt.py`: brings Designer-written scripts into the checks ([Adopting an existing project](#adopting-an-existing-project)) |

## Adopting an existing project

Scripts written in the Designer use `system.*` without importing it and have no `__init__.py`, so the checks fail everywhere the first time they meet a real project. Copy the project's folder into `projects/<name>/src`, then:

```sh
cd projects
uv run poe adopt --check      # list what needs changing, change nothing
uv run poe adopt --baseline   # make the changes, and record what the rules still find
```

`adopt` (`scripts/adopt.py`) makes the mechanical changes: `import system` where a script uses it, and an `__init__.py` re-exporting `code.py`, listed in the package's `resource.json`. With `--baseline` it then records what's left rather than failing on it:

- **ruff:** a `# ruff: noqa: <codes>` line at the top of each file, naming only the rules that file breaks. Fix a file and delete its line, and it's held to every rule again.
- **basedpyright:** `.basedpyright/baseline.json`, which basedpyright reads on every run and shrinks as errors are fixed.

The project then passes every check, and new or edited code meets the full rules. `poe compat` and the tests aren't baselined: a script that isn't valid Jython 2.7 has to be fixed.

## Tooling

The tooling comes from [forgepy](https://github.com/apollogeddon/forgepy)'s `--jython` setup:

- `ruff.toml` extends forgepy's managed Jython base in `.forgepy/ruff-jython.toml`, selects every rule, and turns off the ones that don't fit Jython scripts or Ignition's naming conventions. Scripts are indented with tabs, as the Designer writes them.
- `pyrightconfig.json` extends `.forgepy/pyrightconfig.json`, adds the script folders to the import path, and defines `MYPY` as true so basedpyright reads the type-only imports. Its `stubPath`, `stubs/`, types the gateway internals `library.gateway81` uses that the Ignition API stubs leave out.
- `uv run forgepy sync` refreshes the files in `.forgepy/`; CI fails if they are out of date.
- `conftest.py` registers mocks for the `system.*` modules, so scripts import under pytest exactly as they do in the gateway.

Lefthook runs ruff on staged Python files, and the compatibility check whenever a script under `*/src/` changes.

## The resource sanitiser

Every Designer save rewrites a resource's `lastModification` (who and when) and its `lastModificationSignature`, and may list a `thumbnail.png`; an 8.1 gateway reading projects from disk rewrites them too, reordering keys and dropping the final newline. None of it changes what the resource does, but it turns every save into a diff and every merge into a conflict.

`scripts/sanitise.py` writes every `resource.json` in one canonical form:

| Field | Becomes |
| --- | --- |
| `actor` | `"system"` |
| `timestamp` | `"2025-01-01T00:00:00Z"` |
| `lastModificationSignature` | a fixed value |
| `"thumbnail.png"` in `files` | removed |
| layout | sorted keys, two-space indent, final newline |

Ignition accepts the fixed values and rewrites them on its next save; with the filter, those rewrites never show up as changes. `scripts/setup-git.sh` (or `setup-git.ps1`) enables it as a git clean filter, so files are sanitised as they are staged. You can also run it directly:

```sh
uv run --no-project scripts/sanitise.py --check FILE...   # list files that need it
uv run --no-project scripts/sanitise.py --fix FILE...     # rewrite in place
```

## Library modules

| Module | Purpose |
| --- | --- |
| `library.data` | Dataset rows as dictionaries |
| `library.db` | Named queries on both versions |
| `library.format` | Display formatting |
| `library.history` | Tag history on both versions: `averages` (through `query` and `toPoints`) returns each path's averages as chart points, from `system.historian` on 8.3 and `system.tag.queryTagHistory` on 8.1 |
| `library.log` | Consistently named loggers |
| `library.skin` | The two looks' colours: `palette(skin, extra)` for `session.custom.palette`, and each colour's CSS variable ([Two looks](#two-looks)) |
| `library.udts` | UDT definitions kept as files: import and export |
| `library.seed` | Applies the 8.1 seed spec (`gateway/seed/seed.json`) through a `GatewayConfig` store, which it picks once from the gateway version (none on 8.3) |
| `library.gateway81` | `GatewayConfig` for 8.1: the only module that touches the gateway's internal persistence layer |

## Gateway events

`project`'s gateway events and message handlers are one line each, calling a script module where the work is tested:

| Event | Does |
| --- | --- |
| Startup | Applies the seed (8.1), imports the UDT definitions, then creates or updates a UDT instance per asset in the background, retrying while the database comes up |
| Project update | Exports the UDT definitions back to the files, so a UDT edit made in the Designer becomes a diff (save the project after editing tags) |
| Timer `process` | Every five seconds (fixed delay), `project.gateway.onTick` creates the asset instances until that succeeds, then calls `project.process.tick` to step the plant model on the tags (see [The live process](#the-live-process)) |
| Message handler `recordEvent` | Records an operator's note or acknowledgement and answers the view (`project.events.handle`; see [the demo application](#the-demo-application)) |

The events are written once, in 8.3's format (`ignition/startup/onStartup.py`, `ignition/update/onUpdate.py`, `ignition/timer/<name>/handleTimerEvent.py` with its delay in `resource.json`, and `ignition/message/<name>/handleMessage.py` with its `enabled` and `threadType` in `resource.json`). 8.1 stores gateway events, timers and message handlers as a binary `ignition/event-scripts/data.bin`, so `scripts/generate-event-scripts.sh` builds it from those files with Ignition 8.1's own serializer (in its Docker image), byte for byte reproducibly; CI fails if it is out of date. Run it after changing an event script, a timer or a message handler.

## UDT definitions

The `library` project keeps its UDT definitions as files in `src/udts/<folder>/<name>.json`, so they ship in the gateway image with everything else. `udts/index.json` lists them in import order: a type must come after every type it nests.

The `library.udts` scripts import each definition into `[<provider>]_types_/<folder>`, overwriting what is there, so the files are the source of truth and the gateway converges on them. `exportAll` writes the gateway's definitions back to the files in a canonical form (sorted keys and members, four-space indent, without the bare member placeholders 8.1 adds to nested instances), so a Designer change shows up as a clean diff and 8.1 and 8.3 export the same file.

The equipment types (`blower`, `level`, `mixer`, `pump`) match the asset kinds in the [database](../database/).
