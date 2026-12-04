# Phase 4 evidence

- [comparison.json](comparison.json) contains split totals and individual traces against the original frozen reference set. A case with `match=false` is an error. Human-verification cases have their own summary and represent expected referrals, not confirmed eligibility.
- [maintenance.json](maintenance.json) records both strategies for the baseline and three isolated fictional YAML changes.
- [local_performance.json](local_performance.json) records k6 summaries and sparse resource samples. The workload uses synthetic data and the local Compose API.
- [Independent evaluation protocol](../../docs/INDEPENDENT_EVALUATION.md) is a separate future process. There are no unseen inputs or independently reviewed labels in this folder.

Commands and limitations are in [Evaluation](../../docs/EVALUATION.md) and [Performance](../../docs/PERFORMANCE.md).

The final release review preserved the original raw files and added [public load runs](release_performance_public.json), [isolated load runs](release_performance_isolated.json), and [Trivy reports and metadata](release_os_scan/). The performance methodology and denominators are in [PERFORMANCE.md](../../docs/PERFORMANCE.md).
