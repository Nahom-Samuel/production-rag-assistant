---
doc_id: fastapi-issue-717
source_uri: "https://github.com/fastapi/fastapi/issues/717"
source_group_id: public-issue-717
title: "How to send 204 response?"
---
# Ticket #717: How to send 204 response?

- **Labels:** question, question-migrate
- **Created:** 2019-11-19T14:40:19Z
- **Status:** closed

## User Report

I tried to send 204 response in delete method

Example handler
```
[user].delete('/{order_id}/', tags=['smart order'], status_code=204)
async def cancel_smart_order(
        session: Session = Depends(get_session),
        order_id: UUID = Path(...)
):
    order = await session.get(order_id)

    if order.status != OrderStatus.open:
        raise HTTPException(409, f'Order have status: {order.status}')

    order.status = OrderStatus.canceled

    await session.commit_only(order)
```

But got error `h11._util.LocalProtocolError: Too much data for declared Content-Length`. Seems framefork convert None to null but set content length 0.
