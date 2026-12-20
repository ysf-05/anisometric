# Hosting Anisometric

The public client is built separately from the local operator application. It handles one formula per submission and compares four results for each property in memory. The Research edition remains an independent, precomputed experience. There is no project store, training lookup, crystallography service, file upload or batch endpoint on this site.

## Publishing an interface change

For routine updates, run `npm --prefix apps/anisometric run publish:hosted` from the repository root in a clean checkout of the current GitHub main commit. The command tests and builds the site before deployment. It requires the frontend dependencies, Chromium and a Cloudflare Pages login.

Use Node 24.12 or newer within 24.x. In `apps/anisometric`, install the locked dependencies with `npm ci`, run `npm test`, `npm run format:check`, `npm run build`, `npm run build:hosted` and `npm run test:research` with Playwright Chromium installed. The hosted build stages only the public assets under `dist-hosted/`. Inspect the output and commit the changes. From that same directory, publish the checked commit with an authorised Pages session.

```sh
npx wrangler@4.176.0 pages deploy dist-hosted --project-name anisometric --branch main --commit-hash "$(git rev-parse HEAD)"
```

Production uses Cloudflare Pages Direct Upload. GitHub pushes alone do not deploy. Verify the canonical site, both model responses, rejected inputs, the comparison view and the Research link after deployment. Roll back by redeploying the last verified commit. Production secrets belong in Pages secret bindings only. Keep previews disconnected.

## Inference

The Python 3.11 Modal worker in `worker.py` requires the private read-only `anisometric-models-v2` volume containing only the verified bundle and application reference. The hashes in `configs/application_v2.json` must agree with the local receipts. Never include model files or credentials in a Git commit, build log or frontend. The Modal secret `anisometric-site` supplies the canonical `SITE_ORIGIN`. Deploy changes from the repository root with `modal deploy deploy/worker.py` after validating the trusted runtime. Recheck the workspace's spend, usage and storage allowances before any new upload.

The Pages function requires production bindings `SITE_ORIGIN`, `MODEL_HOST`, `MODAL_KEY` and `MODAL_SECRET`. The proxy token needs access to the model's environment. The edge pins the worker host, validates requests, forwards a rotating visitor pseudonym and returns only versioned estimates and permitted bounds. The worker is limited to one container and four simultaneous inputs. Request limits are best effort across isolates and restarts. Removing the proxy token's environment access disables estimates without taking Research offline.

Treat formulas as non-confidential. The model service caches features in process memory, infrastructure providers can retain technical metadata, and no outputs should be added to repository logs. Repeat the representative formula checks for both properties before switching versions. Never silently substitute a fixture when the API fails.
