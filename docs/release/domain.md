# Running all of Anisometric on a custom domain

**Proposed architecture for a private trial.** Nothing has been provisioned. The existing local site runs the real models. The release build for Pages only includes the research explorer. Both now share the research opening, interactive case studies and tour controls.

## What a visitor would see

A reviewer visits the domain, browses the research and enters a formula on the same site. The browser draws charts, renders crystals and runs the interface. The domain stays the same when a model is called. There is no reviewer account, installation or API key.

| Address (illustrative) | Responsibility |
|---|---|
| `www.example.org` | Deliver the React interface, wireframes, compiled JavaScript, styles, aggregate evidence and approved papers from a static host. Interactive controls work in the browser. |
| `api.example.org` | Process approved prediction and analysis requests through a public HTTPS gateway. A private Python worker loads the existing frozen models, verifies their digests and returns authorised results. |
| Browser storage | Store projects in IndexedDB on the visitor's device with explicit export, import and deletion. Shared browser profiles share data. Only notes support local persistence in the research preview today. |

For example, a request for ZnO would send the formula and property to the API. The worker would run the same composition pipeline and return the estimate and compatible interval, with units and caveats. Structure lookup is independent. If computation is unavailable, the study and papers remain accessible and the interface offers retry. The visitor's computer never needs the Python environment or the model files.

## What still needs engineering

1. **Build a public edition of the full app.** The current [scientific](../../apps/anisometric/src/data/live.ts) and [structural](../../apps/anisometric/src/data/structures.ts) clients target loopback. On a public site those addresses would point to the visitor's computer. Use an explicit production configuration restricted to the approved HTTPS origin. Preserve the loopback clients for local research. Keep synthetic pages, unapproved documents, development routes and private assets out of the public bundle. The current `dist-research` cannot enable inference by changing a URL.
2. **Package the trusted runtime.** Build a pinned Linux CPU container. Retrieve the permitted artefacts from private storage using a server identity, verify hashes before readiness and keep them outside the web root and public repository. Keep raw data, operator projects and model credentials out of both the image and client. The browser must never receive a privileged token.
3. **Expose features individually.** Start with the two properties and their supported outputs. Add batch scoring, ranking, chemical-space placement, comparison and structure lookup only after testing the response fields and source terms. Use server-side eligibility checks where allowed. If the public response cannot explain exclusions safely, disable that workflow. Analogue searches, training membership and historical comparisons need separate clearance. Do not pass through the whole local API.
4. **Protect availability and privacy.** Apply request, batch and compute limits, a short bounded queue, per-client and total quotas, exact origin policy, error redaction and a shutdown control. Keep sensitive requests out of logs. Replace [local project calls](../../apps/anisometric/src/data/projects.ts) with visitor-local storage. Test two independent profiles and blocked storage.
5. **Verify against the local application.** On a private trial host compare canonical identity, units, point predictions, interval endpoints, invalid inputs and complete rankings. Measure cold and warm response times, memory and bursts of simultaneous visitors. Simulate backend failure. Verify no browser request targets localhost, no private assets are downloadable and no visitor can see another visitor's projects. See [the permissions gate](permissions.md) and [measured local performance](hosting.md).

## Host and update workflow

For a low-maintenance trial, connect a cleared GitHub branch to a [Render static site](https://render.com/docs/static-sites) and a separate [Render web service](https://render.com/docs/web-services). The repository may remain private. Confirm the applicable [plan costs](https://render.com/pricing), spending limits, data permissions and any storage charges before enabling either service. For the model service, test the 2 GB tier first if approved. The 512 MB tiers leave limited headroom, and the [free service](https://render.com/docs/free) sleeps after inactivity. A self-managed Linux VM offers another option if someone can maintain security updates, backups, certificates and monitoring.

Register the chosen domain once. Add the site and API hostnames in the hosting dashboard. Copy the host's [DNS records](https://render.com/docs/custom-domains) to the registrar, verify both hostnames and test HTTPS and the root-domain redirect. Keep existing mail records. No DNS changes are needed for routine code releases.

For each update, develop on a branch, check a private preview, run automated tests and approve a merge to the designated release branch. Configure [deployment after CI checks pass](https://render.com/docs/deploys). Restrict previews to approved content. Deploy UI changes independently of the worker. Keep the API backward compatible through the rollout. Run a post-deploy check and [roll back](https://render.com/docs/rollbacks) if it fails. A model change is a separate reviewed scientific release with a new digest and parity checks. An ordinary UI update never retrains a model.
