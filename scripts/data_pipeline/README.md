# Skill Issue synthetic data pipeline

Run from the repository root:

```bash
python -m scripts.data_pipeline generate --mode starter --seed 20261022
python -m scripts.data_pipeline validate
python -m scripts.data_pipeline export
python -m scripts.data_pipeline reproducibility
```

Use `--mode full` for 10,000 learners, 500 skills, 2,000 content items and 500,000 attempts. Outputs are written to `data/generated/<mode>/` as CSV, JSON, SQL and a manifest. The generator uses only the Python standard library, stable IDs, seeded RNG streams, and excludes volatile timestamps from checksums. Full mode is intentionally opt-in because it can require substantial disk and memory for JSON/SQL exports.
