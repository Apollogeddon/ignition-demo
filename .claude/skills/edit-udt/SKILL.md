---
name: edit-udt
description: Change a UDT definition kept as a file in projects/<project>/src/udts, without the develop gateway writing its old definition back over the edit. Use when asked to add, change or remove a UDT, a UDT member or a UDT's alarm or history settings.
---

The files in `projects/<project>/src/udts` are the source of truth: the `project` project's startup event imports every definition listed in `udts/index.json` into `[default]_types_` (overwriting what's there), and its update event exports the gateway's definitions back to the files when the project changes. So on a running develop gateway, an edit made to a file is lost if the project updates before the gateway has imported it.

**In the Designer (the safe default):** edit the type in the Tag Browser, then save the project. The update event writes the gateway's definition to the file. Review the diff: it's normalised (sorted keys, four-space indent).

**In the file:**

1. Edit `udts/<folder>/<name>.json`. A new type goes in `udts/index.json`, after every type it nests (its `UdtInstance` `typeId`s).
2. Import it before anything else changes the project: restart the gateway, whose startup event imports every file (`docker compose -f develop/docker-compose.yml restart gateway`), or on 8.3 import the file through the API (`POST /data/api/v1/tags/import`).
3. Check the gateway log for the import (`docker compose -f develop/docker-compose.yml logs gateway | grep -i udt`), and that the file didn't change back (`git diff`).

Then:

- **Instances** built from the type pick up the change; tag instances themselves aren't files (see the Practices page, Not covered yet).
- **Scripts** that read the members (`project.process`, say) need their tests updated with the new member names.
- **Removing a member** that history or alarms use loses that history's link: say so to the user before removing one.
