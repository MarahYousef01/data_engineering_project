# Pipeline architecture

The original team archives run in dependency order; final integration reuses their exports without repeating cleaning.

```mermaid
flowchart LR
    A[Olist CSVs] --> M[01 Orders and customers]
    A --> I[02 Supporting data]
    J[IBGE JSON API] --> I
    A --> R[03 Products sellers items]
    M -->|orders_clean.csv| R
    M -->|customers| F[04 Final Integration]
    I -->|state geography category| F
    R -->|fact_order_items and dimensions| F
    F --> W[Fact Sales and 3 dimensions]
    W --> S[SQLite and 5 SQL queries]
    S --> D[Dashboard]
    M --> Q[Quality evidence]
    I --> Q
    R --> Q
```

Fact grain: one row per (order_id, order_item_id). Dimensions: customer_id, product_id, seller_id. The existing 11 order items referencing excluded orders are kept in bad_records. Optional missing category mappings are not dropped.

| Original AWS Glue concept | KNIME equivalent |
|---|---|
| Sources / crawlers | CSV Reader, JSON Reader, source schemas and profiling |
| Transform jobs | Duplicate Row Filter, Row Filter, type conversion, GroupBy, Joiner |
| Job output and rejects | CSV Writer to cleaned, bad_records, and curated directories |
| Glue Workflow / triggers | Dependency-ordered KNIME stages; the test harness prepares the same four workflows without rewriting cleaning |
| Data catalog / warehouse | Data dictionaries, explicit table keys, SQLite model |
| Query and reporting | Five SQL queries and dashboard |

All four KNIME stages were successfully re-executed manually from the raw CSV and IBGE JSON sources in a new isolated test directory. The freshly generated fact and dimension outputs are byte-identical to the prior validated exports, with zero foreign-key orphans. See end_to_end_test_results.json. Batch automation is unavailable; test on another PC and confirm packaging with the instructor.
