---
name: new-project
description: Add another Ignition project to the repository (a folder under projects/ that inherits library), with its home page, tests, and its place in the gateway image and develop stack. Use when asked to add a project, split an application, or start a second application beside project.
---

1. **Decide whether it's a project.** A separate project suits a separate application or team with its own pages and release rhythm, or an inheritable layer between `library` and the applications. A page, a module or a set of views for the same users belongs in the existing project: projects multiply Designer sessions, page URLs and scans.
2. **Scaffold it** from `projects/`, with a lower-case name that isn't a Python package's (scaffold refuses `packaging`, `json` and the like, which would shadow its scripts in the checks):

   ```sh
   cd projects
   uv run poe scaffold project <name> --title "<Title>"
   ```

   It writes `projects/<name>/src/project.json` (parent `library`), a `home` module with its test, a `Page/Home` view on the `Hmi` classes mapped to `/`, session properties with its look (`custom.skin`, `hmi` by default; set `web` for a dashboard application) and the colours (`custom.palette`), and adds the project to `pyrightconfig.json`, coverage, and the `# ignite: projects` blocks in `gateway/Dockerfile`, `.dockerignore` and `develop/docker-compose.yml`.
3. **Give it a header,** if it's an application users navigate: copy the `project` project's `Shell/Header` view and its `page-config` dock, and its `getAlarmSummary` (or move them into `library` once two projects share them).
4. **Check:** `uv run poe lint`, `type`, `test`, `views` and `styles`; then rebuild the develop stack (`docker compose -f develop/docker-compose.yml up -d --build`): the new project is mounted and baked into the image, at `/data/perspective/client/<name>`.
5. In a project made with ignite, `ignite sync` keeps the blocks in step too. The project's own files are yours: sync never touches them.
