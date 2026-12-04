# Local container performance

These are local measurements on the Phase 3 release at `90fb2d2`, before adding the read-only mocked-example UI. Docker Desktop reported 6 x86-64 vCPUs and 8,328,552,448 bytes of VM memory (7.76 GiB). The single Uvicorn API container used the release image and default SQLAlchemy pool (5 base connections, up to 10 overflow). PostgreSQL 17.12 ran in the Compose container with `max_connections=100` and its local named volume. The runner used a pinned k6 1.5.0 image on the same Compose bridge and reached the API directly. It did not use the Nginx path, model providers, or a hosted service.

Start the [local release](DEPLOYMENT.md) with its standard settings, then run from the repository root:

```powershell
python -B scripts/local_performance.py
```

The runner checks that the loopback release is fictional and keyless. It restarts only the local API before each run to reset its process-local limiter. Each run uses 20 seconds of constant virtual-user load and 3.5 seconds of post-iteration pacing. Every complete loop has one create, fact update, screen, correction, rescreen and delete. The public demo limit stayed at 180 requests per minute per peer, with a 1,200-per-minute process cap. All virtual users shared one source. The elapsed time includes k6's completion grace window.

| VUs | Elapsed s | Requests | Req/s | HTTP errors | Successful request P50 / P95 / P99 ms | Complete sessions / created |
|---:|---:|---:|---:|---|---|---|
| 1 | 21.54 | 36 | 1.67 | 0/36 | 9.3 / 44.4 / 52.9 | 6/6 |
| 4 | 22.85 | 144 | 6.30 | 0/144 | 29.6 / 175.4 / 233.5 | 24/24 |
| 8 | 23.28 | 205 | 8.81 | 25/205 (12.2%), all HTTP 429 | 57.8 / 359.5 / 462.7 | 27/32 |

At 8 VUs the all-response percentiles were 52.6 / 353.5 / 461.4 ms. Fast rate-limited responses lower those figures, so the table uses successful requests. There were zero unexpected HTTP responses in all runs. Of the 25 rate limits at 8 VUs, 16 blocked creation. Successful operation counts in create/facts/screen/correct/rescreen/delete order were `6/6/6/6/6/6`, `24/24/24/24/24/24`, and `32/32/32/29/28/27`. Five partially completed sessions at 8 VUs had no successful delete during the run. The standard expiry and retention behavior still applies. Completed session P95 times excluding pacing were 98.8, 426.7, and 764.7 ms.

| VUs | Resource samples | Peak sampled PostgreSQL client connections | API peak sampled CPU / memory | PostgreSQL peak sampled CPU / memory |
|---:|---:|---:|---|---|
| 1 | 8 | 1 / 100 | 21.60% / 75.86 MiB | 6.34% / 53.64 MiB |
| 4 | 9 | 4 / 100 | 29.48% / 64.10 MiB | 5.96% / 61.70 MiB |
| 8 | 9 | 5 / 100 | 92.01% / 65.61 MiB | 25.71% / 70.12 MiB |

The PostgreSQL sampler excludes its own connection. It saw zero concurrently active client queries at sample instants, so short concurrent work may have fallen between samples. CPU percent comes from Docker stats, where roughly 100% corresponds to one logical CPU. Peaks are sampled and CPU/memory peaks need not occur together.

The measured limit at eight users was intentional request admission control. No tuning was applied, and there is no before/after optimization result. These short paced samples do not establish a hosted capacity, a saturation point, or an SLO. The database concurrency regression separately tests racing updates to the same session. [Raw k6 summaries and sampling](../benchmark/phase4/local_performance.json) · [Grafana summary documentation](https://grafana.com/docs/k6/latest/get-started/results-output/)
