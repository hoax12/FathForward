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

## Repeated Phase 4 release runs

Use the standard local release quickstart in [DEPLOYMENT.md](DEPLOYMENT.md), then run these commands from the repository root. Both experiments use fictional households and the same released API image. The isolated stack uses an internal network, an ephemeral PostgreSQL database and no published ports. The workload reaches the API directly on the local Docker bridge.

```powershell
python -B scripts/release_performance.py --mode public --output public-repeat.json
docker compose --env-file .env.phase1.local -f compose.capacity.yaml up -d --wait
python -B scripts/release_performance.py --mode isolated --output isolated-repeat.json
docker compose --env-file .env.phase1.local -f compose.capacity.yaml stop
```

Each experiment runs twice with six constant virtual users, 65 seconds of load and 4.5 seconds of pacing after each lifecycle. Each complete lifecycle creates a session, records facts, screens, corrects a fact, rescreens and deletes. All users share one source. Each run restarts its API process to reset the limiter. The public experiment uses the standard 180 requests per minute per peer and keeps the global cap, public restrictions and other security controls in place. The isolated local peer limit is 600 per minute. The elapsed time includes the k6 grace period. Successful latency percentiles use successful requests only.

| Run | Elapsed s | Requests | All / successful req/s | HTTP 429 / unexpected | Successful P50 / P95 / P99 ms | Completed / created |
|---|---:|---:|---:|---:|---:|---:|
| Public 1 | 67.47 | 349 | 5.17 / 4.71 | 31 (8.88%) / 0 | 45.0 / 341.1 / 468.9 | 53/53 |
| Public 2 | 67.22 | 384 | 5.71 / 5.36 | 24 (6.25%) / 0 | 31.8 / 222.4 / 488.6 | 60/60 |
| Isolated 1 | 69.52 | 504 | 7.25 / 7.25 | 0 / 0 | 34.7 / 240.9 / 506.4 | 84/84 |
| Isolated 2 | 68.85 | 504 | 7.32 / 7.32 | 0 / 0 | 35.2 / 223.7 / 583.1 | 84/84 |

| Run | Samples | Peak DB clients / limit (active) | API peak CPU / MiB | DB peak CPU / MiB |
|---|---:|---|---|---|
| Public 1 | 18 | 6/100 (0) | 50.89% / 65.12 | 20.31% / 72.11 |
| Public 2 | 18 | 5/100 (1) | 54.11% / 68.47 | 25.60% / 70.94 |
| Isolated 1 | 18 | 5/100 (0) | 80.35% / 77.24 | 21.67% / 88.56 |
| Isolated 2 | 19 | 5/100 (1) | 118.89% / 69.20 | 27.57% / 89.17 |

The limiter explains the public failures. Connection samples exclude the sampler itself and show ample headroom at this workload. API CPU peaked above one logical core during one isolated run. The paced workload and discrete samples leave the saturation point and the cause of tail latency undetermined. No optimization was applied. The isolated database uses tmpfs, which limits direct comparisons with the public stack's named volume. Both results are local estimates for the stated workload and exclude Nginx and hosted network latency. The runner preserves existing outputs and accepts a new output file path for repeat measurements.

[Public raw results](../benchmark/phase4/release_performance_public.json) · [Isolated raw results](../benchmark/phase4/release_performance_isolated.json)

## Feature-freeze runtime comparison

Repeated the same six-user, 65-second workload with two runs per mode, on the same Docker Desktop VM configuration, with 4.5 seconds of pacing. The public peer limit remained 180/minute and the isolated rate limit remained 600/minute. The API containers reported different image index IDs and an identical platform manifest digest. The isolated root filesystem layer IDs also matched the backend Trivy report. The workload accesses the API directly, so this compares the Python runtime and local environment. It does not measure the Nginx change.

```powershell
python -B scripts/release_performance.py --mode public --output public-candidate.json
python -B scripts/release_performance.py --mode isolated --output isolated-candidate.json
```

| Run | Requests | All / successful req/s | HTTP 429 / unexpected | Success P50 / P95 / P99 ms | Completed / created |
|---|---:|---:|---:|---:|---:|
| Public 1 | 294 | 4.24 / 3.63 | 42 (14.29%) / 0 | 62.2 / 444.3 / 1226.3 | 42/42 |
| Public 2 | 384 | 5.55 / 5.20 | 24 (6.25%) / 0 | 52.2 / 366.2 / 663.6 | 60/60 |
| Isolated 1 | 504 | 7.40 / 7.40 | 0 / 0 | 24.0 / 174.3 / 381.0 | 84/84 |
| Isolated 2 | 504 | 7.26 / 7.26 | 0 / 0 | 35.4 / 243.6 / 661.7 | 84/84 |

The public runs returned 66 rate limits out of 678 requests and had higher successful P95 latency than both Phase 4 public runs (366.2–444.3 ms versus 222.4–341.1 ms). They also processed fewer successful requests per second (3.63–5.20 versus 4.71–5.36). Isolated throughput and session completion were comparable. One isolated run had lower P95 than the baseline range and the other had slightly higher P95. Connection samples peaked at six of 100, with zero active clients at the sampled instants. Public peak API CPU was 219%, higher than the earlier 54%, while isolated peak API CPU was 103%. Sampled API memory peaked at 75.24 MiB and PostgreSQL at 105.1 MiB. The two-run samples and different local load conditions do not establish causation. Treat the public latency increase as an observed regression in this run set. No tuning was applied.

[Public candidate raw results](../benchmark/release-candidate/performance-public.json) · [Isolated candidate raw results](../benchmark/release-candidate/performance-isolated.json)
