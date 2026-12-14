# Semantic layer: business definitions the AI must use
DATASET = {"name": "sales", "description": "One row per order",
           "columns": ["order_id", "order_date", "region", "product", "customer", "amount"],
           "relationships": []}
METRICS = {"revenue": {"metric": "amount", "aggregation": "sum"},
           "orders": {"metric": "order_id", "aggregation": "count"},
           "average_order_value": {"metric": "amount", "aggregation": "avg"}}
TERMS = {"sales": "revenue", "client": "customer", "transaction": "order"}
