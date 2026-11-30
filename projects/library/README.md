# Library

The `library` project is inherited by every application project: its scripts, components and style classes are available in each. It's part of the framework, so `ignite sync` keeps it current; put an application's own code in its own project.

## Script modules

Each is a package under `src/ignition/script-python/library/`, called as `library.<module>.<function>` from scripts and transforms.

| Module | Use it for |
| --- | --- |
| `library.db` | `namedQuery(path, params)` and `namedUpdate(path, params)`: a named query of the calling project, the same on 8.1 and 8.3 |
| `library.data` | `toRows(dataset)`: a dataset as a list of dicts, which scripts shape and tests build easily |
| `library.format` | `duration(seconds)` ("1h 05m") and `percent(ratio, digits)`, with an em dash for unknown values |
| `library.history` | `averages(paths, names, start, end, points)`: tag history as chart points, on 8.1's and 8.3's historian alike |
| `library.log` | `get(name)`: a gateway logger named consistently |
| `library.skin` | `palette(skin, extra)`: every colour in the `hmi` or `web` look, for `session.custom.palette`; `UI`, the shared colours, and `cssName(name)`, a colour's CSS variable ([Two looks](../README.md#two-looks)) |
| `library.udts` | `importAll(project)` and `exportAll(project)`: UDT definitions kept as files (`src/udts/`), imported on start and exported after a save |
<!-- ignite: 8.1 only -->
| `library.seed` | `applyFile()`: an 8.1 gateway's configuration from `gateway/seed/seed.json`; nothing on 8.3 |
<!-- ignite: end 8.1 -->

## Components

Views with parameters, under `src/com.inductiveautomation.perspective/views/Hmi/`. Embed one with an Embedded View (`path`, `params`), or repeat it over a list with a Flex Repeater (`path`, `instances`).

| View | Parameters | Shows |
| --- | --- | --- |
| `Hmi/AnalogIndicator` | `label`, `value` (text), `units`, `fill` (0-100), `normalLow`, `normalHigh` (0-100), `valueClass` | A value on a grey track with its normal range shaded; the value takes an alarm colour when the script that shapes it says it's abnormal |
| `Hmi/AlarmCounts` | `critical`, `high`, `medium`, `low` | Alarm counts by priority: outlined at zero, in the priority's colour, with its name, above it |

## Style classes

A component names classes instead of carrying styles (projects/README.md, Design principles). The gateway drops `gap`, `height` and the `border` shorthand from a class, so `stylesheet.css` sets those for the same class names, along with the narrow-screen rules. `uv run poe styles` checks this list against the classes in `src/`.

Each class is in the HMI look. A view root carries `Skin/Hmi` or `Skin/Web` (from `session.custom.skin`), classes with no style of their own: under `Skin/Web`, `stylesheet.css` gives the same classes the web look (white rounded cards on slate, a navy header), and defines the shared colours as CSS variables for both, `var(--ui-text)` to `var(--ui-highlight)` (the names in `library.skin`). The alarm classes look the same in both.

| Class | Use it for |
| --- | --- |
| `Hmi/Page` | A page's root: the neutral grey background, type and padding |
| `Hmi/PageTitle` | A page's title |
| `Hmi/Header` | The header dock's bar |
| `Hmi/HeaderTitle` | The system's name in the header |
| `Hmi/HeaderMeta` | Secondary header text, such as the clock; hidden on a phone |
| `Hmi/Nav` | A navigation link in the header |
| `Hmi/NavActive` | Added to the current page's link |
| `Hmi/Panel` | A titled group on a page: flat, with a hairline border |
| `Hmi/PanelTitle` | A panel's title |
| `Hmi/Row` | A row of panels; give its container `wrap: wrap` |
| `Hmi/Label` | A value's label |
| `Hmi/Value` | A value: dark, tabular figures, right-aligned |
| `Hmi/Units` | A value's units |
| `Hmi/Muted` | Secondary text and notes |
| `Hmi/State/On` | A running or open state: solid dark fill, no colour |
| `Hmi/State/Off` | A stopped or closed state: an outline |
| `Hmi/Analog/Track` | An analog indicator's track; the view shades the normal range on it |
| `Hmi/Analog/Fill` | An analog indicator's value bar |
| `Hmi/Abnormal` | A value outside its normal range: dark and bold, with an indicator bar in the High alarm colour (the bar is in `stylesheet.css`) |
| `Hmi/Chip` | A small boxed label: alarm counts, an abnormal value |
| `Hmi/Alarm/None` | No alarm: transparent, the text's own colour |
| `Hmi/Alarm/Critical` | Priority 1, red with white text |
| `Hmi/Alarm/High` | Priority 2, orange with black text |
| `Hmi/Alarm/Medium` | Priority 3, yellow with black text |
| `Hmi/Alarm/Low` | Priority 4, cyan with black text |

<!-- ignite: example -->
The Waterworks example's own classes, which only the template and projects made with `--example` have:

- **Alarm:** `Alarm/Table`
- **Banner:** `Banner/Bad`, `Banner/Ok`
- **Card:** `Card`
- **Heat:** `Heat/Cell`, `Heat/Day`, `Heat/Text`, `Heat/TextDark`
- **Kpi:** `Kpi/Bad`, `Kpi/Caption`, `Kpi/Good`, `Kpi/Label`, `Kpi/Led`, `Kpi/Value`
- **Layout:** `Layout/CardClickable`, `Layout/CardHead`, `Layout/CardSelected`, `Layout/ChartRow`, `Layout/Gauges`, `Layout/Kpis`, `Layout/Page`, `Layout/PageSubtitle`, `Layout/PageTitle`, `Layout/Row`, `Layout/Table`
- **Pill:** `Pill/Ack`, `Pill/Bad`, `Pill/Base`, `Pill/Info`, `Pill/Note`, `Pill/Ok`
- **Plant:** `Plant/Band`, `Plant/Button`, `Plant/Canvas`, `Plant/Equipment`, `Plant/GaugeRow`, `Plant/Panel`, `Plant/Popup`, `Plant/Schematic`, `Plant/Spark`, `Plant/Tag`, `Plant/Value`
- **Progress:** `Progress/Bar`, `Progress/Track`
- **Section:** `Section/Subtitle`, `Section/Title`
- **Shell:** `Shell/Badge`, `Shell/Brand`, `Shell/Header`, `Shell/Links`, `Shell/Meta`, `Shell/Nav`, `Shell/NavActive`, `Shell/Skin`
- **Text:** `Text/Body`, `Text/Muted`, `Text/Strong`
<!-- ignite: end -->
