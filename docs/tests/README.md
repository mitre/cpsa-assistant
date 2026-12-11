<!-- © 2026 The MITRE Corporation. All Rights Reserved. -->

# Tests

Tests are grouped by the functionality they exercise:

```text
test/
├── common/                 # Shared file-writing helpers
├── augment_data/
│   ├── augmentations/       # Payload generation, persistence, and CLI
│   └── interleavings/       # Merging, mappings, provenance, and validation
├── database/               # Database initialization
├── evaluation/             # Evaluation CLI output with mocked model services
├── metrics/
│   ├── score/              # Goal scoring and suggestion incorporation
│   ├── rewards/            # Missing-variable reward components
│   └── test_metrics_persistence.py
├── model_io/               # Adapters and database/prompt configuration
├── packaging/              # Installed command workspace and packaged resources
├── run_and_parse_analysis/ # CPSA execution and condensed analysis
├── test_questions/         # Existing input data
└── test_answers/           # Existing expected-output data
```

Run the complete suite from the project root:

```bash
uv run pytest
```

Run one area:

```bash
uv run pytest test/metrics
uv run pytest test/augment_data/interleavings
```

Some tests execute CPSA and require `cpsa4` and `cpsa4shapes` on `PATH`.
Shared temporary database fixtures live in `test/conftest.py`; protocol-merging
fixtures live in `test/augment_data/interleavings/conftest.py`.
