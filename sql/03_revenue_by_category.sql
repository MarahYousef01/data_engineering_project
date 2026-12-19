-- Q3: Which product categories generate the highest item revenue?
SELECT COALESCE(NULLIF(product_category_name,''),'Unknown') AS category,
       COUNT(*) AS items_sold, ROUND(SUM(price),2) AS item_revenue_brl
FROM fact_order_items
GROUP BY COALESCE(NULLIF(product_category_name,''),'Unknown')
ORDER BY item_revenue_brl DESC
LIMIT 10;
