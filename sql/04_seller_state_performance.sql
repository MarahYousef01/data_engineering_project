-- Q4: Which seller states have the highest sales and freight cost?
SELECT seller_state, COUNT(*) AS items_sold,
       ROUND(SUM(price),2) AS item_revenue_brl,
       ROUND(AVG(freight_value),2) AS avg_freight_brl
FROM fact_order_items
GROUP BY seller_state
ORDER BY item_revenue_brl DESC;
