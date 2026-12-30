# Hosting Anisometric

The public site boots the same LiveApp as the local workspace. The hosted entry excludes synthetic mode. The registry snapshot in `apps/anisometric/hosted/registry.json` describes the pinned Version 2 services with the HTTP pool limit and a public licensing notice. Serving this metadata as a static asset lets a visitor read the site without waking a prediction container. Refresh it with `scripts/sync_hosted_registry.py` against a verified local service and review the public fields whenever the model changes. The separate `/research/` permalink serves the aggregate explorer independently. The full interactive research page is at `/#research`.

## What happens to inputs

- Cloudflare Pages serves the static UI, bundled crystals, illustrations and reviewed publications. Its Functions proxy only the listed API operations on the canonical origin. All input should be non-confidential. Providers can retain technical metadata.
- The authenticated prediction worker has read-only model access and no outbound network. It validates and runs one complete pool of at most 128 candidates. The site can report training or calibration membership of supplied queries, strict substitution relationships, distances and aggregate counts. It does not distribute the training table, original training-row strings, measured anchor values or weights. Version 1 remains historical. The optional Version 1 model bundle is absent from the public service.
- A separate authenticated worker has no volume mount. It prepares candidate pools, queries the fixed COD destination and converts CIFs with the bounded parser. Requests carry a random tab identifier. Per-tab caches are temporary and can disappear on eviction, worker sleep or reload. Re-run preparation or re-import a file if its session has expired. Save a project to retain the current snapshot.
- Browser projects use IndexedDB on the current origin and profile. No project API is public. Anyone using that profile can reopen them. Export before clearing site data. Backups and recovery files are checked locally and marked unverified on import. Never publish a project as validated evidence.

## Private analytics

The production Pages project injects Cloudflare Web Analytics at deployment. Use Web Analytics for visits, referring sites, countries and performance. A visit can include several page views. Neither figure identifies people. Filter to the production hostname. Workspace changes use fragments, so use the separate counts below for navigation.

Production binds the D1 database `anisometric-usage` as `USAGE_DB`. Apply `apps/anisometric/hosted/usage.sql` before deploying to a fresh project. For the daily totals, open D1 Studio and run `SELECT * FROM daily_usage ORDER BY day DESC, metric`. There is no public read route. The UI sends only a fixed label to the same-origin `POST /api/usage` route. This route never calls Modal. The database stores UTC day, fixed metric, action count, successful prediction rows and per-run distinct composition counts. Never store inputs, user or session identifiers, structure files, prediction values or raw events here.

- For workspace labels, actions count entries including initial loads. `comparison` counts a new compatible set of at least two materials shown in Compare. Reopening a set can count again. Browser counts are best effort and can be blocked or imitated.
- For `bandgap`, `tc` and the corresponding `screen_` (Discover) and `legacy_` entries, actions count server responses with successful predictions. Discover supplies a workspace hint, stripped before proxying. Failed rows do not count. Compositions are deduplicated within each run only. Totals can include examples and repeat runs.
- The D1 counters skip DNT and Global Privacy Control requests. Late writes, daily limits and unavailable bindings can lead to undercounts. No prediction depends on a successful write. To pause these counters remove the production D1 binding and redeploy. Web Analytics has a separate switch in Pages.

## Publishing an interface change

For routine updates, run `npm --prefix apps/anisometric run publish:hosted` from the repository root in a clean checkout of the current GitHub main commit. The command tests and builds the site before deployment. It requires the frontend dependencies, Chromium and a Cloudflare Pages login.

Use Node 24.12 or newer within 24.x. In `apps/anisometric`, install the locked dependencies with `npm ci`, run `npm test`, `npm run format:check`, `npm run build`, `npm run build:hosted` and `npm run test:research` with Playwright Chromium installed. The hosted build stages only the public assets under `dist-hosted/`. Inspect the output and commit the changes. From that same directory, publish the checked commit with an authorised Pages session.

```sh
npx wrangler@4.176.0 pages deploy dist-hosted --project-name anisometric --branch main --commit-hash "$(git rev-parse HEAD)"
```

Production uses Cloudflare Pages Direct Upload. GitHub pushes alone do not deploy. Verify the canonical site, both model responses, rejected inputs, the comparison view and the Research link after deployment. Roll back by redeploying the last verified commit. Production secrets belong in Pages secret bindings only. Keep previews disconnected.

## Inference

**The atlas bundle.** The profile, the compound map and the current band-gap model need a third folder on the volume, `atlas_bundle`, whose manifest hash must match `results/atlas/receipt.json`. Without it the worker still serves the earlier models and the site hides the profile and the map. Update in this order, because the new worker answers both old and new clients and the new site does not work fully with the old worker:

1. `modal volume put anisometric-models-v2 results/atlas/local/atlas_bundle /atlas_bundle`
2. `modal deploy deploy/worker.py`
3. Check a prediction and a profile on the current site, then publish the interface as described above.

The bundle adds 93 MB to the volume. In a local rehearsal the worker peaked at about 590 MB of memory, so its limits are unchanged. The publish command asks the live service for the new model first and stops if step 2 has not been done.

The Python 3.11 Modal worker in `worker.py` requires the private read-only `anisometric-models-v2` volume containing only the verified bundle and application reference. The hashes in `configs/application_v2.json` must agree with the local receipts. Never include model files or credentials in a Git commit, build log or frontend. The Modal secret `anisometric-site` supplies the canonical `SITE_ORIGIN`. Deploy changes from the repository root with `modal deploy deploy/worker.py` after validating the trusted runtime. Recheck the workspace's spend, usage and storage allowances before any new upload.

The Pages function requires production bindings `SITE_ORIGIN`, `MODEL_HOST`, `MODAL_KEY` and `MODAL_SECRET`. The proxy token needs access to the model's environment. The edge pins the worker host, validates requests, forwards a rotating visitor pseudonym and forwards only the configured operations. The earlier /api/estimate endpoint remains compatible. Both workers scale down to zero and allow at most one container each. The edge pins the specimens endpoint separately. Keep the same main environment for both. Request limits are best effort across isolates and restarts. Removing the proxy token's environment access disables estimates without taking Research offline.

Treat formulas as non-confidential. The model service caches features in process memory, infrastructure providers can retain technical metadata, and no outputs should be added to repository logs. Test both properties, discovery eligibility, the chemical atlas, the research lab, project backup and restore, and CIF validation on the canonical site after a release. Never silently substitute a fixture when the API fails.
