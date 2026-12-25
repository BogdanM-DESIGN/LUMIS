# LUMIS Studio

For the shared Supabase and Cloudflare app follow [SETUP.md](SETUP.md).

## Local offline mode

From the repository root, use Node.js 24+ with built-in SQLite. No package install is required.

```sh
node studio/server.mjs
# Open http://127.0.0.1:4177
node --test studio/database.test.mjs
```

Local, single-user catalog. Keep it on loopback. There is no login or remote sync.
The first launch creates the eight Cloud designs using the shade choices from LUMIS/data/cloud.js.
To replace a legacy catalog, stop Studio, back up studio/data/studio.sqlite, then run this once from the repository root. This deletes all previous products and variants while preserving materials and simulations.

```sh
node --input-type=module -e "import {openStore} from './studio/database.mjs'; openStore('studio/data/studio.sqlite',{replaceLegacy:true}).close()"
```

For the existing shared database, run [cloud.sql](sql/cloud.sql) once as the project owner in the same maintenance window as deploying the matching Studio build. It saves a private snapshot of the old products and replaces only the product catalog. For new projects use SETUP.md.
Studio reads render files and fonts from LUMIS, and never writes to the storefront.
Changing branches can remove the Studio code or referenced assets. Stop the server before switching branches.

- Open a card to edit its name, status, internal notes or optional base price in lei (stored as integer bani).
- Model type and SKU are permanent. Archive discontinued models. Each saved configuration gets a permanent suffix such as /01. Add another variant to record a different configuration.
- The initial eight configurations reflect the Cloud gallery. Options are frozen on first launch. New models use one of the four existing option sets. Images illustrate the original models only.
- With Studio stopped, copy studio/data/studio.sqlite to back up the catalog. This file is ignored by Git. Restore with the server stopped.
- For an isolated demo, run `STUDIO_DB=:memory: PORT=4178 node studio/server.mjs` and open http://127.0.0.1:4178. Demo data disappears on exit.

## Materials and cost simulator

Open /costs.html#materials to enter filament spools or /costs.html#simulator for a manual scenario. Material records share the local SQLite file with products. Record net filament mass, price in RON, source, date and VAT basis. Use separate records for new quotes if preserving old prices matters. Archive old records to hide them from new selections. No stock is deducted.

The simulator models one finished unit. Blank means unknown. Enter zero explicitly where applicable. CSV exports are snapshots of inputs and results. Save a named draft to persist it. Open Simulări salvate to edit or compare selected scenarios. Saved prices are snapshots. Select a current material to adopt a new quote. No storefront changes are made.

- Filament = sum of grams used × spool price / net spool grams, including support and purge.
- Print = (filament + hours × all-inclusive printer rate) / (1 − reject percentage / 100). Each failed attempt consumes a full print. Keep one-off development expenses separate.
- Production = print + components + assembly minutes × hourly labour / 60 + packaging.
- Gross margin (%) = 100 × (net revenue − production) / net revenue, undefined at zero revenue.
- Contribution before advertising = net revenue × (1 − commission percentage / 100) − production − seller shipping. Excludes unallocated overhead and taxes. Use consistent VAT treatment and supply net revenue directly.

Test all Studio modules with `cd studio && npm ci && npm test`.

## Cloud bundles

Open /costs.html#cloud. Choose one to three positions from left to right. Each distinct shape uses a manual unit cost in lei or a snapshot of a completed simulation's production cost. Repeated positions use the same quote. Enter the shared kit, mounting and packaging costs once. Exclude these from individual quotes to avoid double counting. The three totals compare prefixes of the current selection with the same shared expenses. Missing costs remain unknown.

Saved sets use the simulations table with values.cloud set to true and one line per active position. They appear in Seturi Cloud. Open a set and reselect a simulation to adopt its latest price. Saving a copy preserves the original.

Enter a separate selling price excluding VAT for each whole bundle. Gross profit equals selling price less production cost. Gross margin is gross profit divided by selling price, expressed as a percentage. Zero revenue leaves margin undefined. Shipping, commissions, advertising and taxes are excluded. Saving preserves all three prices and any remaining comparison positions alongside the selected set.
