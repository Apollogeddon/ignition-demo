# 0010: Two looks, HMI and web, from one set of views

**Status:** Accepted

## Context

The template's screens follow ISA-101's high-performance HMI: grey for normal and colour only for alarms, which suits the people who run the process. Ignition applications also serve people who follow it without running it, such as managers, maintenance planners and customers, who expect a web dashboard. Before the HMI restyle the example had that look. A team needs both without keeping two copies of every view.

Perspective offers three places a look can live:

- style classes and the project stylesheet, which are CSS;
- a component's own colour properties, which the charts, gauges, tanks and LED display draw from, and which ignore CSS variables;
- values a script returns.

## Decision

The look is a session property, `session.custom.skin` (`hmi` by default, or `web`). Every top-level view binds `Skin/Hmi` or `Skin/Web` onto its root's classes. The same views, classes and scripts serve both:

- The `Hmi/*` classes are in the HMI look. `library`'s stylesheet restyles them under `.psc-Skin\/Web`, and a project's stylesheet does the same for its own classes.
- A colour that differs between the looks is a name, not a literal. `library.skin` and a project's palette dict hold each name's HMI and web value.
- A style uses the name's CSS variable, which the stylesheet defines under each skin's class.
- A component's own colour property binds to `session.custom.palette.<name>`, which the session binds to `palette(skin)`.
- A script that returns colours takes the skin, from a binding that includes `{session.custom.skin}`.
- Tests check that the stylesheet's variables match the palettes, and that every name a view uses exists.

## Consequences

- One set of views, and either look per project, per page (a literal `Skin/Web` on a root) or per session (Waterworks' header switch).
- Both looks keep the alarm colours and states as they are, and change only presentation.
- A colour can't be pasted in as a literal any more. A view's own colour properties need a binding, which the Designer shows but doesn't make for you.
- Each class with a web look has two definitions, its style class and a `Skin/Web` rule, to keep in step.
- A component that can't read CSS costs a binding per colour property: the Waterworks example has 137.

## Alternatives considered

- **Two sets of views, one per look:** every change made twice, and the copies drift.
- **Perspective themes:** a theme is a gateway-wide CSS file installed outside the project, which the template doesn't manage. It can't reach a component's own colour properties either.
- **CSS variables everywhere:** the charts, gauges, tanks and LED display draw their colour properties without reading CSS, so those needed the palette anyway.
- **Expression bindings with both literals** (`if(skin = "web", "#2563EB", "#4E6E8E")`): this repeats every colour in every view, where the palette names it once.
