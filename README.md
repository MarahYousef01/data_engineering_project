# Cloud Data Pipeline with KNIME

## Project overview

This project implements a cloud-data-pipeline-style workflow using
**KNIME Analytics Platform** instead of AWS Glue, with the instructor's
approval. It uses the Brazilian E-Commerce Public Dataset by Olist to
demonstrate data ingestion, profiling, cleaning, data-quality
validation, and preparation for analysis.

This README documents the three team contributions and a separate, tested final integration workflow that consumes their existing cleaned and curated outputs.

## Team responsibilities

-   Marah: Orders, Customers, Order Reviews and Order Payments.
-   Rama: Products, Sellers, Order Items, data-quality validation, fact-table preparation and analytical SQL.
-   Ibrahim: Geolocation, Product Category Translation, additional JSON source. Final integration reuses the three members' exported outputs without repeating ingestion or cleaning.

## Tools

-   KNIME Analytics Platform
-   CSV files
-   SQLite (five SQL queries executed using the exported data)

## Data files and row counts

| Output file | Original rows | Exported rows |
|---|---:|---:|
| `orders_clean.csv` | 99,441 | 99,426 |
| `customer_clean.csv` | 99,441 | 99,441 |
| `reviews_clean.csv` | 99,224 | 98,410 |
| `payments_clean.csv` | 103,886 | 103,883 |
| `products_clean.csv` | 32,951 | 32,951 |
| `sellers_clean.csv` | 3,095 | 3,095 |
| `order_items_clean.csv` | 112,650 | 112,650 |
| `geolocation_cleaned.csv` | 1,000,163 | 19,010 |
| `product_category_name_translation_cleaned.csv` | 71 | 71 |
| `brazil_states.csv` | | 27 |

The exported files are stored under `data/cleaned/`.

## Data preparation and cleaning

### 1. Orders

Input: `olist_orders_dataset.csv`

-   Imported and profiled 99,441 rows and 8 columns.
-   Kept `order_id`, `customer_id`, and `order_status` as String.
-   Converted the five timestamp columns to Date&Time using
    `yyyy-MM-dd HH:mm:ss`.
-   Found no missing values in `order_id`, `customer_id`, or
    `order_status`.
-   Reviewed missing timestamps and retained them where they may be
    meaningful, such as orders that did not reach a delivery stage.
-   Checked `order_id` for duplicates; no duplicate IDs were removed.
-   Grouped orders by `order_status` and counted records in each status.
-   Removed 15 selected records with missing customer-delivery
    timestamps and statuses `delivered`, `approved`, or `created`.
-   Exported 99,426 rows to `orders_clean.csv`.

### 2. Customers

Input: `olist_customers_dataset.csv`

-   Imported and profiled 99,441 rows and 5 columns.
-   Found no missing values in the five columns.
-   Confirmed 99,441 unique `customer_id` values.
-   Converted `customer_zip_code_prefix` from Integer to String because
    it is an identifier, not a quantity.
-   Checked for duplicate `customer_id` values; no duplicates were
    removed.
-   Exported 99,441 rows to `customer_clean.csv`.

### 3. Order Reviews

Input: `olist_order_reviews_dataset.csv`

-   Imported 99,224 rows and 7 columns, retaining 98,410 unique review IDs after the original duplicate filter.
-   Found no missing values in `review_id`, `order_id`, or
    `review_score`.
-   Preserved missing review titles and comment messages because written
    comments are optional.
-   Corrected the date parser to Date&Time with `yyyy-MM-dd HH:mm:ss`. Recovered both timestamps for all 98,410 retained records by exact matching on review ID and order ID; every non-date field was preserved.
-   Retained the first row per review ID using the original duplicate filter (814 duplicate IDs removed).
-   Checked the review-score range: minimum 1 and maximum 5.
-   Exported 98,410 rows to `reviews_clean.csv`.

### 4. Order Payments

Input: `olist_order_payments_dataset.csv`

-   Imported and profiled 103,886 rows and 5 columns.
-   Found no missing values in the five columns.
-   Checked duplicate payment records using `order_id` and
    `payment_sequential`; no duplicates were removed.
-   Investigated zero-value payments: 9 records were found (6 with
    payment type `voucher` and 3 with `not_defined`).
-   Removed the 3 records where `payment_value` was 0 and `payment_type`
    was `not_defined`.
-   Preserved the 6 zero-value voucher records and small voucher
    payments such as 0.01.
-   Exported 103,883 rows to `payments_clean.csv`.

### 5. Products

Input: `olist_products_dataset.csv`

-   Imported and profiled 32,951 rows and 9 columns.
-   Verified that `product_id` was present and unique using Duplicate Row Filter and Rule-based Row Filter.
-   Preserved optional missing attributes: 610 missing category names, name lengths, description lengths and photo counts, and two missing weight/dimension records.
-   No duplicate keys or invalid records were found under the applied checks.
-   Exported 32,951 rows to `products_clean.csv`.

### 6. Sellers

Input: `olist_sellers_dataset.csv`

-   Imported and profiled 3,095 rows and 4 columns.
-   Found no missing values or duplicate seller IDs.
-   Validated required seller and location fields and checked the ZIP prefix range (0 to 99,999).
-   Converted `seller_zip_code_prefix` from Integer to String to match the customer ZIP code convention; no zero-padding was applied.
-   Exported 3,095 rows to `sellers_clean.csv`.

### 7. Order Items

Input: `olist_order_items_dataset.csv`

-   Imported and profiled 112,650 rows and 7 columns.
-   Found no missing required values or duplicate composite keys (`order_id`, `order_item_id`).
-   Validated the required identifiers, positive item numbers, positive prices and non-negative freight values.
-   Retained locally valid order items and separated unmatched references during fact-table integration.
-   Exported 112,650 rows to `order_items_clean.csv`.

## Data-quality rules

| Rule | Validation | Result |
|---|---|---|
| Order ID uniqueness | `order_id` must be non-missing and unique in Orders. | Passed: 0 missing IDs; 99,441 unique IDs; no duplicates removed. |
| Customer referential integrity | Every Orders `customer_id` should exist in Customers. | The existing Joiner export contains 15 customers without matching cleaned orders (not 15 orders without customers). This output has a legacy misleading filename. |
| Review score validity | `review_score` must be between 1 and 5. | Passed: minimum 1, maximum 5, and 0 missing scores. |


### Additional quality rules (Products, Sellers and Order Items)

| Rule | Validation | Result |
|---|---|---|
| Product key integrity | `product_id` must be non-missing and unique | Passed: 32,951 unique products; zero rejected rows. |
| Seller integrity | Non-missing unique seller ID and required location fields; valid ZIP prefix | Passed: 3,095 unique sellers; zero rejected rows. |
| Order-item validity | Unique composite key, required fields present, item number and price positive, freight non-negative | Passed: 112,650 unique order items; zero rejected rows. |

Invalid-row outputs are stored under `data/bad_records/`. The three cleaning branches rejected zero rows. Empty tables on these branches are expected.

## Fact-table preparation

The order-item grain is one line item in an order, with the composite key `order_id` and `order_item_id`.

Three KNIME inner joins integrate the cleaned Order Items with Products (`product_id`), Sellers (`seller_id`) and Marah's cleaned Orders (`order_id`).

| Join validation | Unmatched order items |
|---|---:|
| Products | 0 |
| Sellers | 0 |
| Cleaned Orders | 11 |

The 11 unmatched order items were exported separately to `data/bad_records/items_missing_clean_order.csv`. They remain in the cleaned order-item file but are excluded from the curated output.

The enriched fact table contains **112,639 rows and 25 columns**, with a unique composite key. It is exported to `data/curated/fact_order_items.csv`. This is an intermediate analytical fact output for the team's final warehouse integration. Do not join raw payments or reviews directly at order-item grain without addressing their cardinality.

## SQL analysis

| Script | Question |
|---|---|
| `sql/01_orders_by_status.sql` | How many orders are in each status? |
| `sql/02_average_review_score.sql` | What is the average review score by order status? |
| `sql/03_revenue_by_category.sql` | Which product categories generate the highest item revenue? |
| `sql/04_seller_state_performance.sql` | What are the sales volumes, item revenues and average freight values by seller state? |
| `sql/05_revenue_by_customer_region.sql` | Which customer regions have the highest item revenue? |

Queries 01 and 02 were executed on the existing cleaned Orders and Reviews tables. Queries 03 and 04 were rerun against the existing KNIME-exported fact table and their results matched the previously committed outputs. Query 05 uses the new fact and customer dimension. All five query results are saved in `documentation/`. Revenue refers to the sum of item prices in Brazilian reais (BRL), not payment totals.

## Workflows and execution

1. Clone or download the repository and open KNIME Analytics Platform.
2. Import `workflows/data_eng_project.knwf` for the orders/customer data pipeline.
3. Ensure that the cleaned Orders file exists at `data/cleaned/orders_clean.csv`.
4. Import `workflows/Products_Sellers_Order_Items_Pipeline.knwf`.
5. Before executing the second workflow on another computer, configure the CSV Readers and Writers to point to that computer's repository location. The exported workflow currently uses absolute paths rooted at `E:\Data_Engineering_Project`.
6. Ensure the `data/cleaned/`, `data/bad_records/` and `data/curated/` output folders exist, then execute the nodes.
7. Verify the output row counts above. The second workflow was successfully executed with 27 nodes before being exported in reset state; rerun it to regenerate node outputs.

The data dictionary, validation summary and query results are available under `documentation/`.

## Final warehouse integration

The separate `workflows/Final_Integration.knwf` workflow consumes seven existing CSV exports. It has 19 nodes and does not rerun raw data ingestion, cleaning, or the three original fact joins.

| Output in `data/curated/` | Rows | Key |
|---|---:|---|
| `fact_sales.csv` | 112,639 | order_id + order_item_id |
| `dim_customer.csv` | 99,441 | customer_id |
| `dim_product.csv` | 32,951 | product_id |
| `dim_seller.csv` | 3,095 | seller_id |

- Fact Sales projects keys and measures from the existing `fact_order_items.csv`; no original fact rows are lost or duplicated.
- Product dimension left-joins category translations.
- Customer and seller dimensions left-join the state/region reference and ZIP-prefix geolocation.
- All original dimension keys and base attributes were preserved. Optional missing translations and coordinates remain missing rather than dropping records.
- All four exports were generated by the KNIME workflow on 24 December 2026. Independent validation found no duplicate or missing keys, fact-to-dimension orphans, or differences from the expected source joins. See `documentation/final_integration_quality_results.json`.

### Targeted Reviews correction

The original published Reviews export had all 98,410 values missing in both date columns. The local branch now restores the exact timestamps from the original CSV, using the unique (review_id, order_id) pair, and preserves every other field. The original Reviews conversion node now uses Date&Time with the correct pattern; its duplicate filter retains the same keys and exports the original seven-column schema. The original file names and other cleaning pipelines are unchanged. See `documentation/review_date_fix_results.json`. The corrected Reviews branch was successfully re-executed in the isolated Stage 01 KNIME workflow: 98,410 retained records, zero timestamp mismatches, and other fields match after normalizing line endings in review comments. See documentation/end_to_end_stage_01.json.

The original Orders export retains date-level values rather than full time-of-day timestamps; the final fact intentionally preserves this source granularity. No existing Orders data was changed.

### Run final integration

Import the three original team workflows only if their exported inputs need to be regenerated. Otherwise import `workflows/Final_Integration.knwf` directly and select **Execute all**. On the tested machine, its CSV paths use the project root `E:\Olist_Integration_Clean`. On another computer, reconfigure the seven CSV Readers and four CSV Writers to the corresponding repository paths. The Products/Sellers/Order Items and Ibrahim archives remain unchanged. Only the Reviews branch of the Orders/Customer source archive was corrected locally.

## Local SQLite warehouse and dashboard

The local SQLite database is generated from the tested KNIME exports. The three dimensions and Fact Sales have actual primary keys and foreign-key constraints; SQLite integrity and foreign-key checks passed. The database is intentionally excluded from version control because it is large. The repository contains the CSV exports, data dictionary, SQL and reproducible build script instead.

From the repository root:

```bash
python -m pip install pandas plotly
python scripts/build_warehouse.py
```

- Database: `warehouse/olist_warehouse.sqlite` (local only).
- Dashboard: open `dashboard/index.html` in a browser; it displays all five query results.
- Dictionary: `documentation/final_warehouse_data_dictionary.csv`.
- To prepare archives for another computer without editing the repository originals: `python scripts/prepare_workflows.py --output PATH_TO_NEW_FOLDER`. Import the generated local copies; the CSV locations are mapped to the current project directory. Existing output files should not be regenerated unless needed; original writer overwrite policies are preserved.

## Performance comparison

Same grouped item-revenue query; identical results (74 categories), seven warm alternating runs in one SQLite database, excluding loading and index creation.

| Data model | Median execution time (ms) |
|---|---:|
| Clean source tables joined at query time | 2167.459 |
| Existing wide fact | 300.649 |
| Star schema | 1916.819 |

The wide fact is fastest for this particular query. The star schema reduces the work relative to the full source joins, and provides separately maintained dimensions and referential integrity; it is not claimed to outperform every denormalized representation. See `documentation/performance_comparison.json`.

## Dataset attribution

**Brazilian E-Commerce Public Dataset by Olist**\
Source: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce

## Final delivery checklist and safe execution

- Shared eight-rule audit: [rules and results](documentation/shared_quality_rules.csv); all eight exported-data checks passed (zero violations in clean tables). Reproduce with python scripts/validate_team_outputs.py.
- [Full cleaned-data dictionary](documentation/cleaned_data_dictionary.csv) and [source row counts](documentation/source_row_counts.csv).
- Raw exclusions independently recovered: 15 orders, 3 payments, 814 review IDs, 261,831 geolocation exact duplicates, and 33 remaining invalid-coordinate records after deduplication. These are separate files in data/bad_records; original KNIME outputs were not changed.
- Ibrahim's geographic filter uses latitude -34 to 6 and longitude -74 to -34, then aggregates by ZIP. Translation mapping is unique and complete for its 71 source rows; 13 products have categories absent from reference, retained as unmapped.
- Independent timestamp comparison matched all 98,410 retained reviews to the original CSV, zero date mismatches (handles optional trailing seconds).
- [Architecture and Glue equivalence](documentation/architecture.md) ([diagram](documentation/architecture.png)), [demo checklist](documentation/demo_checklist.md), [quality report](documentation/shared_quality_report.html).
- The four existing KNIME workflows are the project stages. The test helper scripts/prepare_end_to_end.py creates machine-local copies in a new directory using a project-relative path manifest, isolates all writes, and links the customer validation join to its original clean branches. It does not alter original archived workflows.
- Fresh raw-to-curated execution: PASS. All four KNIME stages were reset and executed manually in sequence in a newly prepared isolated directory, including the IBGE JSON branch. All curated outputs are byte-identical to the validated exports; all three fact-to-dimension foreign-key checks passed. See [end-to-end test results](documentation/end_to_end_test_results.json). Batch automation is unavailable on the installed KNIME version; a second-PC native-relative-path test and instructor confirmation of four-stage packaging remain required. Validation was performed locally before publication to the contribution branch.

- Actual report screenshots: [quality](screenshots/quality_report.png) and [dashboard](screenshots/dashboard.png). These document existing results, not fresh workflow-node execution.

- Fresh analytics retest: PASS. All five SQL queries produced exactly the same results from the new isolated KNIME outputs; SQLite integrity and foreign-key checks passed, and the dashboard was regenerated. The repeated performance test returned identical category results (74 groups); median times: source joins 2176.071 ms, wide fact 321.004 ms, star schema 2232.110 ms. The star was slightly slower than source joins in this retest, demonstrating timing variability. Both measured tests are retained; see documentation/end_to_end_performance_retest.json.

### Interactive dashboard

Open dashboard/index.html locally in a browser (no internet required). The Overview filters by purchase year, customer region, and product category. It uses fact_sales at item grain; unique orders and reviews are deduplicated at order level for the selected items. The SQL results tab preserves the five unfiltered, verified SQL outputs, including queries over all cleaned orders.

Rebuild just the dashboard: python scripts/build_dashboard.py. Running scripts/build_warehouse.py also generates the new dashboard. The design and filter interactions were tested on desktop and mobile; see documentation/dashboard_validation.json.
