# LUMIS Studio

From the repository root, use Node.js 24+ with built-in SQLite. No package install is required.

```sh
node studio/server.mjs
# Open http://127.0.0.1:4177
node --test studio/database.test.mjs
```

Local, single-user catalog. Keep it on loopback. There is no login or remote sync.
The first launch copies models, choices and presets from LUMIS/data/catalog.js.
Studio reads render files and fonts from LUMIS, and never writes to the storefront.
Changing branches can remove the Studio code or referenced assets. Stop the server before switching branches.

- Open a card to edit its name, status, internal notes or optional base price in lei (stored as integer bani).
- Model type and SKU are permanent. Archive discontinued models. Each saved configuration gets a permanent suffix such as /01. Add another variant to record a different configuration.
- The initial eight configurations reflect the storefront cards. Options are frozen on first launch. New models use one of the three existing option sets. Images illustrate the original models only.
- With Studio stopped, copy studio/data/studio.sqlite to back up the catalog. This file is ignored by Git. Restore with the server stopped.
- For an isolated demo, run `STUDIO_DB=:memory: PORT=4178 node studio/server.mjs` and open http://127.0.0.1:4178. Demo data disappears on exit.
