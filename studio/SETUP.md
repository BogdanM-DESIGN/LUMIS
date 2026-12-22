# LUMIS Studio · Two-person setup

Only the static assets and login screen are public. The app reads and writes data through the Supabase Data API with the signed-in user's session. Both approved accounts can read and edit all Studio records. Refresh the list or page to see changes. Revision checks reject stale writes.

## 1. Supabase project owner

1. Create a Free project in an EU region. Save the database password in a password manager. Enable the Data API. Turn automatic grants off and automatic row-level security on. The schema also configures explicit grants and policies.
2. In Authentication, keep Email enabled and disable **Allow new users to sign up** and anonymous sign-ins. In Users, create two users with distinct temporary passwords and auto-confirm their email addresses. Share each password privately. Each user can change it under **Cont și activitate → Schimbă parola** after login.
3. In the SQL Editor for the empty project, run [schema.sql](sql/schema.sql) once. Run the private import from step 2 below, then paste [members.sql](sql/members.sql) into a new query. Replace the two UUID placeholders with the user IDs from Authentication, keeping the quotes. Replace the labels with display names. Run it. Only the owner needs dashboard access.
4. To revoke access, delete that user's row from studio_members in the Table Editor. Both users are editors, neither has permission to edit memberships or delete shared records from the app. User removal does not erase previously downloaded copies.

## 2. Transfer the existing catalog once

The local SQLite database stays separate. Stop edits during transfer and keep a copy of studio/data/studio.sqlite. From the repository root with Node 24, run `node studio/export.mjs` to regenerate the private file `studio/data/import.sql`. Paste it into the SQL Editor once after creating the tables. It contains business records. Do not commit or publish it. Imports preserve IDs, material snapshots and variants. Revisions and activity start afresh. Do not reimport over a live database.

## 3. Cloudflare Pages

In Workers & Pages choose Create application, Continue to Pages, Import an existing Git repository. Authorize GitHub for BogdanM-DESIGN/LUMIS only. Create a separate Pages project for Studio.

| Setting | Value |
|---|---|
| Production branch | codex/lumis-studio |
| Framework preset | None |
| Root directory | studio |
| Build command | npm run build |
| Output | dist |
| NODE_VERSION | 24 |
| SUPABASE_URL | Project URL from Connect |
| SUPABASE_PUBLISHABLE_KEY | Public key beginning with sb_publishable_ |

Use production variables only. Disable preview branch builds under Settings → Builds → Branch control. Restrict changes to the deployment branch to trusted authors. Never put database passwords, service role keys or secret keys into the build. Only deploy the generated dist directory. The build reads the repository's LUMIS fonts, catalog and selected images. It never includes SQLite, import files or the storefront bundle.

Fallback for a local build with the same two public variables exported in your shell:
`cd studio && npm ci && npm run build && (cd dist && zip -qr ../studio.zip .)`.
Use that ZIP in a separate Pages Direct Upload project. Cloudflare does not convert a Direct Upload project to Git integration.

## 4. Check the deployment

- Open the pages.dev URL signed out. Only the login should be visible. Use separate browser profiles to sign in as each person. Change temporary passwords.
- Verify six imported products. In Simulator costuri, save a named draft. In the second profile open Simulări salvate → Actualizează lista. Open the draft, change it and save a copy. Select both rows to compare.
- Open the same simulation in both profiles. Save one edit, then try saving the older one. Studio should report a conflict. Save a copy before refreshing if necessary.
- In Cont și activitate check the activity list and download a JSON export. Store exports privately. This is a manual data snapshot, without Supabase Auth accounts or passwords. It does not replace a restorable PostgreSQL dump. For full database backups use the [Supabase backup guide](https://supabase.com/docs/guides/platform/backups) regularly and before schema changes. The app has no background backup job.

## Local development

Run `cd studio && npm ci && npm test` for SQLite, cost and PostgreSQL policy tests. PGlite runs PostgreSQL locally with simulated auth roles. It does not test the hosted project. The local server remains a separate single-user SQLite sandbox. Cloud deployments read the options from the catalog at build time. Keep existing option IDs compatible with saved products.
