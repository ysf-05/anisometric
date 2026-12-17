# C · One site, with an independent evidence layer

**Candidate for the first deployment trial — static Pages only, after clearance. No host selected for inference.** The monitored local measurements below are sufficient to reject an unmodified public server. They cannot predict remote capacity. No external service, billing account, domain or remote model copy was created.

The static entry uses the same research components, aggregate selectors, typography and wire forms as the full workspace. It opens immediately with both case studies, interactive landscape, element counts, matched results, intervals and a guided route. It has no model, external connection or project endpoint. Notes are optional and local to the current browser profile. The private review build adds the three preserved documents. The application keeps its live and explicitly synthetic modes separate.

After rights and load checks, add an approved capability to this same navigation with a narrowly scoped remote adapter. Keep the existing local adapter loopback-only. Load research and the landing page before checking readiness. Announce startup only on explicit status, then provide retry and visible unavailability on timeout. The remote adapter, public project persistence beyond notes and public live estimates are deliberately absent. Never fill gaps with cached or synthetic guesses.

## Actual measurements

Apple Silicon, macOS, Python 3.11, trusted Version 2 bundle and local HTTP. Separate processes, one run per setting, no structure or project service in the measurement. The setting requests OpenMP, OpenBLAS and MKL thread counts. It does not emulate a provider's CPU allocation. Startup covers process launch, verification and the first property registry read. Times include HTTP and JSON. These are samples with possible warm filesystem caches, not percentiles.

| Requested threads | Startup | First gap | Repeat | 12 formulas | Peak child RSS | Four simultaneous calls |
|---|---:|---:|---:|---:|---:|---|
| 1 | 4.003 s | 136.5 ms | 2.4 ms | 140.8 ms | 301 MiB | 1 success, 3 busy |
| 2 | 2.458 s | 122.7 ms | 2.6 ms | 125.7 ms | 305 MiB | 1 success, 3 busy |

The scientific Python environment used about 472 MiB on disk, the serving bundle 54 MiB and application reference 684 KiB, excluding OS, build cache, OpenMP libraries and any image layers. Repeat with the authorised operator environment by running `python scripts/measure_local_service.py --threads 1` and then `--threads 2` in separate invocations. It checks responses and prints timings, memory and status counts only. A 512 MB plan has little margin for large pools, extra dependencies or multiple workers.

A clean static build had 9 files, about 604 KiB allocated locally. The review edition had 12 files, about 992 KiB including all three PDFs. Its JS was 106.49 kB gzip and CSS 18.64 kB gzip. On a local nested path with fresh browser contexts and no remote requests, time through font readiness was as follows.

| Engine | 1440 px | 820 px | 390 px |
|---|---:|---:|---:|
| Chromium | 290 ms | 143 ms | 156 ms |
| WebKit | 542 ms | 1,786 ms | 453 ms |
| Firefox | 860 ms | 274 ms | 494 ms |

Single observations include automation overhead. An earlier WebKit run reached about 12 s. These measurements exclude cloud latency and real mobile hardware. The separate full build warns about the lazy crystal renderer chunk at 568 kB minified. It is absent from the static site.

## Provider comparison

Published terms checked 16 December 2026. Prices in USD, excluding taxes. Confirm eligibility and limits again before any trial.

| Option | Published cost and constraints | Assessment |
|---|---|---|
| [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) | GitHub Free supports public repositories. 1 GB published site limit and soft 100 GB monthly bandwidth limit. | Suitable scale for this measured static build, subject to content and usage rules. No Python process. Avoid custom domains, paid plans and metered runners. |
| [Render Free](https://render.com/docs/free) | 750 free hours per workspace each month. Idle services sleep after 15 minutes and can take about a minute to wake. [Free compute](https://render.com/docs/compute-plans) has 0.1 CPU and 512 MB. | One month of continuous use can consume nearly all hours. Cold starts may exceed the current client deadline. Little RSS margin. Check bandwidth and build limits, payment settings and suspension behaviour first. |
| [Hugging Face CPU Basic](https://huggingface.co/docs/hub/en/spaces-gpus) | 2 vCPU, 16 GB RAM, 50 GB disk, free hourly compute. A new Docker or Gradio Space requires paid membership. [Individual PRO](https://huggingface.co/pricing) lists $9/month. | More headroom, no demonstrated zero-cost new compute account. Check private asset isolation, sleeping and account eligibility. |
| [Cloud Run](https://cloud.google.com/run/pricing) | Request-based Tier 1 allowance includes 180,000 vCPU-seconds, 360,000 GiB-seconds and 2 million requests per month, shared within billing scope. | Scale to zero with minimum instances set to zero. Usage beyond allowances, builds, registry, logging and egress can cost money. Requires billing approval. Autoscaling limits alone do not cap charges. |
| Browser or precomputed examples | Static transfer only, subject to bandwidth and reuse terms. | WASM would distribute weights and require a parity-tested implementation of the full feature pipeline. Individual example panels also require output permission. Neither is included. Frozen aggregate demonstrations already work. |

## Rehearsal and launch checklist

1. Follow [permissions and security](permissions.md). No hosted benchmarks or remote parity claims are possible yet. No local Docker runtime was available. Before selecting compute, obtain explicit host and rights approval. Measure a minimal Linux image on the actual candidate plan, recording installed bytes, peak memory, cold starts after sleep, warm p50/p95 latency for both properties and maximum requests, concurrency, throttling and outage recovery. Reject plans that cannot serve reviewers reliably within hard resource and cost bounds. Check reference, unsupported and alias cases against trusted local points, intervals, property units and model identities privately.
2. For a local rehearsal use Node 24.12+ in the 24.x series. From `apps/anisometric`, run `npm ci`, `npx playwright install chromium firefox webkit`, `python3 scripts/research_evidence.py`, `npm run build:research` and `npm run test:research`. For the private paper review run `ANISOMETRIC_PAPER_REVIEW=1 npm run build:research` then `node scripts/check-review.mjs` and `python3 -m http.server 5291 --bind 127.0.0.1 --directory dist-review`. Use a different free port if required.
3. Only after approval, install the [inert workflow template](../../deploy/pages.yml.example) in the cleared release repository under `.github/workflows/pages.yml`. Review and pin action versions, enable [Pages with GitHub Actions](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages) and restrict the environment to the approved main branch and reviewers. Confirm free runner eligibility. The manual dispatch compares its SHA with the approved input. That comparison cannot substitute for independent approval. Enable the PDF option only with separate clearance. Upload only the tested static directory, never the full Vite build, repository or caches.
4. Verify the exact signed-out URL, fragment refresh, both properties, notices, phone layout, document downloads, blocked storage and absence of external calls on the served bytes. Add the public link to the README only then. For rollback, disable publication or redeploy the previously cleared hash from reviewed source. Do not publish historical main as a fallback.

For a full website with live predictions, see the [custom domain and update plan](domain.md).
