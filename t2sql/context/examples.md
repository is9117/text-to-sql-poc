# Example Queries

This file contains high-quality natural language to SQL examples.

---

## Example 1: Monthly Revenue by Country

**Question**: 지난달 국가별 매출 상위 5개? (Top 5 countries by revenue last month?)

**SQL**:
```sql
SELECT
    c.country_code,
    SUM(o.total_amount) AS revenue
FROM orders o
JOIN customers c ON o.customer_id = c.id
WHERE o.shipped_at >= date_trunc('month', CURRENT_DATE) - INTERVAL '1 month'
  AND o.shipped_at < date_trunc('month', CURRENT_DATE)
  AND o.status IN ('shipped', 'delivered')
GROUP BY c.country_code
ORDER BY revenue DESC
LIMIT 5;
```

**Notes**: Use shipped_at for revenue recognition, not created_at. Filter by completed orders only.

---

## Example 2: Product Category Performance

**Question**: What are the best-selling product categories this quarter?

**SQL**:
```sql
SELECT
    p.category,
    COUNT(DISTINCT oi.order_id) AS order_count,
    SUM(oi.quantity) AS units_sold,
    SUM(oi.line_total) AS total_revenue
FROM order_items oi
JOIN products p ON oi.product_id = p.id
JOIN orders o ON oi.order_id = o.id
WHERE o.shipped_at >= date_trunc('quarter', CURRENT_DATE)
  AND o.status IN ('shipped', 'delivered')
GROUP BY p.category
ORDER BY total_revenue DESC
LIMIT 10;
```

**Notes**: Join through order_items to get product details. Include only completed orders.

---

## Example 3: Customer Order Frequency

**Question**: How many customers have placed more than 3 orders in the last 6 months?

**SQL**:
```sql
SELECT COUNT(*) AS customer_count
FROM (
    SELECT customer_id
    FROM orders
    WHERE created_at >= CURRENT_DATE - INTERVAL '6 months'
      AND status NOT IN ('cancelled')
    GROUP BY customer_id
    HAVING COUNT(*) > 3
) subq;
```

**Notes**: Use created_at for order counting (not shipped_at). Exclude cancelled orders.

---

## Example 4: Inventory Status

**Question**: Which products are low on stock (less than 50 units) in any warehouse?

**SQL**:
```sql
SELECT
    p.sku,
    p.name,
    w.code AS warehouse_code,
    i.quantity_available
FROM inventory i
JOIN products p ON i.product_id = p.id
JOIN warehouses w ON i.warehouse_id = w.id
WHERE i.quantity_available < 50
  AND p.is_active = TRUE
  AND w.is_active = TRUE
ORDER BY i.quantity_available ASC
LIMIT 100;
```

**Notes**: Filter by active products and warehouses. Use quantity_available, not quantity_reserved.

---

## Example 5: Return Rate Analysis

**Question**: What's the return rate for each product category last month?

**SQL**:
```sql
SELECT
    p.category,
    COUNT(DISTINCT o.id) AS total_orders,
    COUNT(DISTINCT r.order_id) AS returned_orders,
    ROUND(100.0 * COUNT(DISTINCT r.order_id) / NULLIF(COUNT(DISTINCT o.id), 0), 2) AS return_rate_pct
FROM orders o
JOIN order_items oi ON o.id = oi.order_id
JOIN products p ON oi.product_id = p.id
LEFT JOIN returns r ON o.id = r.order_id AND r.status IN ('approved', 'received', 'refunded')
WHERE o.delivered_at >= date_trunc('month', CURRENT_DATE) - INTERVAL '1 month'
  AND o.delivered_at < date_trunc('month', CURRENT_DATE)
  AND o.status = 'delivered'
GROUP BY p.category
ORDER BY return_rate_pct DESC
LIMIT 10;
```

**Notes**: Use delivered_at for return rate calculation. Include only completed deliveries. Use LEFT JOIN for returns to include orders without returns.
