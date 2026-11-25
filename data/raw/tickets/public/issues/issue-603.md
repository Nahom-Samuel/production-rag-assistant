---
doc_id: fastapi-issue-603
source_uri: "https://github.com/fastapi/fastapi/issues/603"
source_group_id: public-issue-603
title: "about threads issue with fastapi."
---
# Ticket #603: about threads issue with fastapi.

- **Labels:** question, question-migrate
- **Created:** 2019-10-08T11:18:18Z
- **Status:** closed

## User Report

Hi, I have a question about the threads issue with fastapi.


When I run the example from tutorial `uvicorn main:app --reload --port 4681 --host [ip]` with the following `main.py`
```python
from fastapi import FastAPI
app = FastAPI()
[user].get("/")
def read_root():
    return {"Hello": "World"}
[user].get("/items/{item_id}")
def read_item(item_id: int, q: str = None):
    return {"item_id": item_id, "q": q}
```

and it show up the following information
```
INFO: Started server process [18983]
INFO: Waiting for application startup.
INFO: Uvicorn running on http://[ip]:4681 (Press CTRL+C to quit)
```

__then I use `ps -o nlwp 18983` to see how many threads this process (18983) is using.__

However, everytime when I send a request to this service, the number of threads increase without being closed. To be more specific, __when I send 1000 requests, this process ended up with 1000 threads running.__

This is problematic because I tried to serve another more complicated applications, allocating arbitrary number of threads would finally get my machine out of resources.

Is there any thing I could have done wrong?
Thanks in advance!

## Resolution / Discussion

### Response 1

Interested also to this question. Run it also on my machine with multiple workers and observed similar behaviour for each one of them. Would like to know what's happening as we are thinking of using fastAPI for some production service that would be running long term.

### Response 2

Can you share your environment (starlette, fastapi, uvicorn, python, and operating system versions)?

Can you check if you get the same behavior if you change the endpoints to be async def?

### Response 3

Also can you check if you get the same behavior when running uvicorn without the —reload flag?

### Response 4

I get the same behavior with `--reload` flag.
However interestingly, this is solved after I use async def ...

My environments:
Ubuntu 16.04.6 LTS
Python 3.6.9 :: Anaconda, Inc.
starlette                 0.12.8
fastapi                   0.38.1
uvicorn                   0.9.0
