# LUMIS Studio · Two-person setup

Only the static assets and login screen are public. The app reads and writes data through the Supabase Data API with the signed-in user's session. Both approved accounts can read and edit all Studio records. Refresh the list or page to see changes. Revision checks reject stale writes.

## 1. Supabase project owner

1. Create a Free project in an EU region. Save the database password in a password manager. Enable the Data API. Turn automatic grants off and automatic row-level security on. The schema also configures explicit grants and policies.
2. In Authentication, keep Email enabled and disable **Allow new users to sign up** and anonymous sign-ins. In Users, create two users with distinct temporary passwords and auto-confirm their email addresses. Share each password privately. Each user can change it under **Cont și activitate → Schimbă parola** after login.
3. In the SQL Editor for the empty project, run [schema.sql](sql/schema.sql) once. Run the private import from step 2 below, then paste [members.sql](sql/members.sql) into a new query. Replace the two UUID placeholders with the user IDs from Authentication, keeping the quotes. Replace the labels with display names. Run it. Only the owner needs dashboard access.
4. To revoke access, delete that user's row from studio_members in the Table Editor. Both users are editors, neither has permission to edit memberships or delete shared records from the app. User removal does not erase previously downloaded copies.

## 2. Transfer the existing catalog once

The local SQLite database stays separate. Stop edits during transfer and keep a copy of studio/data/studio.sqlite. From the repository root with Node 24, run `node studio/export.mjs` to regenerate the private file `studio/data/import.sql`. Paste it into the SQL Editor once after creating the tables. It contains business records. Do not commit or publish it. Imports preserve IDs, material snapshots and variants. Revisions and activity start afresh. Do not reimport over a live database.

## 3. Automatic deployment to Cloudflare Pages

The existing Direct Upload project is `lumis-studio` at https://lumis-studio-e80.pages.dev. Keep it in place. GitHub Actions runs [Deploy LUMIS Studio](../.github/workflows/studio-pages.yml) on pushes to `codex/lumis-studio` affecting Studio, its deployment files, or its shared catalog, fonts and images. Changes on other branches do not publish. Cloudflare calls the production target `main`. That label is independent of the GitHub branch.

Configure these under **Settings → Secrets and variables → Actions** in BogdanM-DESIGN/LUMIS.

| Kind | Name | Value |
|---|---|---|
| Variable | LUMIS_SUPABASE_URL | Supabase project URL |
| Variable | LUMIS_SUPABASE_PUBLISHABLE_KEY | Public key beginning with sb_publishable_ |
| Variable | LUMIS_CLOUDFLARE_ACCOUNT_ID | Cloudflare account ID |
| Secret | LUMIS_PAGES_TOKEN | Cloudflare API token with Account → Cloudflare Pages → Edit for the hosting account only |

The Pages token can edit other Pages projects in that account. Only trusted collaborators should have repository write access. For rotation, replace the secret, verify a deployment, then revoke the old token. Never add a Cloudflare token, Supabase secret key or database password to the repository or to public build variables.

The build runs the Studio tests and produces a one-day static artifact. Only the publish step receives the token. It sends the artifact to Pages using the pinned Wrangler CLI. Check the Actions run and the commit hash under Pages → Deployments. GitHub can retry the failed job after a configuration fix. Re-run only the latest production commit to avoid rolling back newer changes. For an urgent rollback use the previous successful production deployment in Cloudflare. Database schema changes are separate and do not run in this workflow.

Manual fallback with SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY set locally:
`cd studio && npm ci && npm run build && (cd dist && zip -qr ../studio.zip .)`.
Upload only the resulting static ZIP to the existing Pages project.

## 4. Check the deployment

- Open the pages.dev URL signed out. Only the login should be visible. Use separate browser profiles to sign in as each person. Change temporary passwords.
- Verify six imported products. In Simulator costuri, save a named draft. In the second profile open Simulări salvate → Actualizează lista. Open the draft, change it and save a copy. Select both rows to compare.
- Open the same simulation in both profiles. Save one edit, then try saving the older one. Studio should report a conflict. Save a copy before refreshing if necessary.
- In Cont și activitate check the activity list and download a JSON export. Store exports privately. This is a manual data snapshot, without Supabase Auth accounts or passwords. It does not replace a restorable PostgreSQL dump. For full database backups use the [Supabase backup guide](https://supabase.com/docs/guides/platform/backups) regularly and before schema changes. The app has no background backup job.

## Local development

Run `cd studio && npm ci && npm test` for SQLite, cost and PostgreSQL policy tests. PGlite runs PostgreSQL locally with simulated auth roles. It does not test the hosted project. The local server remains a separate single-user SQLite sandbox. Cloud deployments read the options from the catalog at build time. Keep existing option IDs compatible with saved products.
