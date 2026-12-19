# Cloud Data Pipeline with KNIME

## Project overview

This project implements a cloud-data-pipeline-style workflow using
**KNIME Analytics Platform** instead of AWS Glue, with the instructor's
approval. It uses the Brazilian E-Commerce Public Dataset by Olist to
demonstrate data ingestion, profiling, cleaning, data-quality
validation, and preparation for analysis.

This README documents the contributions of Marah Yousef (Orders and Customer Data) and Rama Firas (Products, Sellers and Order Items). The remaining team contribution and final warehouse integration will be added separately.

## Team responsibilities

-   Marah: Orders, Customers, Order Reviews and Order Payments.
-   Rama: Products, Sellers, Order Items, data-quality validation, fact-table preparation and analytical SQL.
-   Ibrahim: Geolocation, Product Category Translation, additional JSON source and the remaining warehouse integration (pending).

## Tools

-   KNIME Analytics Platform
-   CSV files
-   SQL (Person 1 query files are prepared; Person 2 queries were executed in SQLite on the KNIME output)

## Data files and row counts

| Output file | Original rows | Exported rows |
|---|---:|---:|
| `orders_clean.csv` | 99,441 | 99,426 |
| `customer_clean.csv` | 99,441 | 99,441 |
| `reviews_clean.csv` | 98,410 | 98,410 |
| `payments_clean.csv` | 103,886 | 103,883 |
| `products_clean.csv` | 32,951 | 32,951 |
| `sellers_clean.csv` | 3,095 | 3,095 |
| `order_items_clean.csv` | 112,650 | 112,650 |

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

-   Imported and profiled 98,410 rows and 7 columns.
-   Found no missing values in `review_id`, `order_id`, or
    `review_score`.
-   Preserved missing review titles and comment messages because written
    comments are optional.
-   Converted `review_creation_date` and `review_answer_timestamp` to
    Date&Time.
-   Checked `review_id` for duplicates; no duplicate review IDs were
    removed.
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
| Customer referential integrity | Every Orders `customer_id` should exist in Customers. | 15 left-unmatched rows were reported by the Joiner and exported separately for investigation. |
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

Queries 01 and 02 are prepared for the final database setup. Queries 03 and 04 were executed in SQLite using the actual KNIME-exported fact table, with results saved in `documentation/`. Revenue refers to the sum of item prices in Brazilian reais (BRL), not payment totals.

## Workflows and execution

1. Clone or download the repository and open KNIME Analytics Platform.
2. Import `workflows/data_eng_project.knwf` for the orders/customer data pipeline.
3. Ensure that the cleaned Orders file exists at `data/cleaned/orders_clean.csv`.
4. Import `workflows/Products_Sellers_Order_Items_Pipeline.knwf`.
5. Before executing the second workflow on another computer, configure the CSV Readers and Writers to point to that computer's repository location. The exported workflow currently uses absolute paths rooted at `E:\Data_Engineering_Project`.
6. Ensure the `data/cleaned/`, `data/bad_records/` and `data/curated/` output folders exist, then execute the nodes.
7. Verify the output row counts above. The second workflow was successfully executed with 27 nodes before being exported in reset state; rerun it to regenerate node outputs.

The data dictionary, validation summary and query results are available under `documentation/`.

## Dataset attribution

**Brazilian E-Commerce Public Dataset by Olist**\
Source: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
