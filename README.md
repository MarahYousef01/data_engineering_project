# Cloud Data Pipeline with KNIME

## Project overview

This project implements a cloud-data-pipeline-style workflow using
**KNIME Analytics Platform** instead of AWS Glue, with the instructor's
approval. It uses the Brazilian E-Commerce Public Dataset by Olist to
demonstrate data ingestion, profiling, cleaning, data-quality
validation, and preparation for analysis.

> This README documents the contribution of **Person 1 -- Orders &
> Customer Data**. The full team project also includes the other
> members' datasets and workflow contributions.

## My responsibilities

I prepared four Olist datasets: Orders, Customers, Order Reviews, and
Order Payments. The cleaned outputs were exported as CSV files for later
team integration.

## Tools

-   KNIME Analytics Platform
-   CSV files
-   SQL (query files prepared; execution is pending final database
    setup)

## Data files and row counts

  Output file               Original rows   Exported rows
  ----------------------- --------------- ---------------
  `orders_clean.csv`               99,441          99,426
  `customers_clean.csv`            99,441          99,441
  `reviews_clean.csv`              98,410          98,410
  `payments_clean.csv`            103,886         103,883

The exported files are expected under `data/cleaned/`.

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
-   Exported 99,441 rows to `customers_clean.csv`.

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

## Data-quality rules

  -----------------------------------------------------------------------
  Rule                    Validation              Result
  ----------------------- ----------------------- -----------------------
  Order ID uniqueness     `order_id` must be      Passed: 0 missing IDs;
                          non-missing and unique  99,441 unique IDs; no
                          in Orders.              duplicates removed.

  Customer referential    Every Orders            15 left-unmatched rows
  integrity               `customer_id` should    were reported by the
                          exist in Customers.     Joiner and exported
                                                  separately for
                                                  investigation.

  Review score validity   `review_score` must be  Passed: minimum 1,
                          between 1 and 5.        maximum 5, and 0
                                                  missing scores.
  -----------------------------------------------------------------------


## Dataset attribution

**Brazilian E-Commerce Public Dataset by Olist**\
Source: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
