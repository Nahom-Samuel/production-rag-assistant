---
doc_id: fastapi-starter-routing
source_uri: fixture://fastapi/routing
source_group_id: manual-starter-routing
title: Routing (Starter Fixture)
---
# Routing

FastAPI routes can declare path parameters in the function signature. The matching URL segment is parsed and passed to the path operation.

```python
@app.get("/items/{item_id}")
def read_item(item_id: int):
    return {"item_id": item_id}
```
