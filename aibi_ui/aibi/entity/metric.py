# Semantic layer: business definitions the AI must use instead of guessing
DATASET = {
    "name": "sales",
    "description": "One row per customer order",
    "columns": ["order_id", "order_date", "region", "product", "customer", "amount"],
    "column_types": {"order_id": "integer", "order_date": "date", "region": "text",
                     "product": "text", "customer": "text", "amount": "number"},
    "column_descriptions": {"order_id": "Unique order number", "order_date": "Day the order was placed",
                            "region": "Sales region", "product": "Product sold",
                            "customer": "Customer who placed the order", "amount": "Order value"},
    # descriptive: these are lookup dimensions of the single sales table
    "relationships": [
        {"from": "sales.region", "to": "region", "type": "many-to-one"},
        {"from": "sales.product", "to": "product", "type": "many-to-one"},
        {"from": "sales.customer", "to": "customer", "type": "many-to-one"},
    ],
}

# Query fields (metric, aggregation, per_*) feed the query service; the rest is documentation.
METRICS = {
    "revenue": {"metric": "amount", "aggregation": "sum",
                "formula": "SUM(sales.amount)", "description": "Total order value"},
    "orders": {"metric": "order_id", "aggregation": "count",
               "formula": "COUNT(sales.order_id)", "description": "Number of orders"},
    "average_order_value": {"metric": "amount", "aggregation": "sum",
                            "per_metric": "order_id", "per_aggregation": "count",
                            "formula": "Revenue / Orders", "description": "Revenue divided by orders"},
}
TERMS = {"sales": "revenue", "client": "customer", "transaction": "order"}
