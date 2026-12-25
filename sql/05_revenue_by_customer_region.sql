-- Q5: Which customer regions generate the most item revenue?
SELECT COALESCE(c.region_name, 'Unknown') AS customer_region,
       COUNT(*) AS items_sold,
       ROUND(SUM(f.price), 2) AS item_revenue_brl
FROM fact_sales AS f
JOIN dim_customer AS c ON f.customer_id = c.customer_id
GROUP BY customer_region
ORDER BY item_revenue_brl DESC, customer_region;
