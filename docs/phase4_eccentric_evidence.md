# Eccentric evidence retention

Keep both archives with the working copy. They live under the ignored `results/` directory. A fresh checkout needs these archives separately to inspect the recorded failed runs.

| Archive | Contents | SHA-256 |
|---|---|---|
| `results/phase3-eccentric-evidence.zip` | Four original eccentric attempts, their inputs and logs, and the Phase 3 study metadata | `dcebee1df23b229f0c119eed57f578864845d8e30692214cfeeb1c72d5802540` |
| `results/phase4-eccentric-evidence.zip` | Both Phase 4 eccentric diagnostics, with case inputs, solver and mesh logs, residual and measurement histories, terminal fields, and the relaxation measurement extractor | `b286c486c9ab109393c626bff0ac194752de09419f514fb51a6b5ce764913547` |

Check the archive hashes with PowerShell `Get-FileHash`. To restore the report paths in a fresh workspace, extract the Phase 3 archive into `results/phase3-run-01/` and the Phase 4 archive into `results/`. Both archives include a per-file checksum manifest. The Phase 4 archive provides the complete per-iteration CSV histories and the terminal field snapshots. The relaxation run's intermediate binary field snapshots remain in the original local run directory.

For an audit of the restored original attempts, run the following from the repository root with an unused output path.

```powershell
.\.venv\Scripts\python.exe -m respiraflow.phase4_eccentric --phase3-run results/phase3-run-01 --output results/phase4-eccentric-audit-review
```

Use the saved CSVs and logs to review the [pressure-correction diagnostic](../reports/phase4/report.md#d--eccentric-solver-investigation) and the [momentum-relaxation diagnostic](../reports/phase4/eccentric_relaxation_diagnostic.md).
