---
doc_id: fastapi-issue-4041
source_uri: "https://github.com/fastapi/fastapi/issues/4041"
source_group_id: public-issue-4041
title: "BrokenResourceError"
---
# Ticket #4041: BrokenResourceError

- **Labels:** question, answered, question-migrate
- **Created:** 2021-10-12T19:10:46Z
- **Status:** closed

## User Report

### First Check

- [X] I added a very descriptive title to this issue.
- [X] I used the GitHub search to find a similar issue and didn't find it.
- [X] I searched the FastAPI documentation, with the integrated search.
- [X] I already searched in Google "How to X in FastAPI" and didn't find any information.
- [X] I already read and followed all the tutorial in the docs and didn't find an answer.
- [X] I already checked if it is not related to FastAPI but to [Pydantic]([redacted-github-url]).
- [X] I already checked if it is not related to FastAPI but to [Swagger UI]([redacted-github-url]).
- [X] I already checked if it is not related to FastAPI but to [ReDoc]([redacted-github-url]).

### Commit to Help

- [x] I commit to help with one of those options 👆

### Example Code
app.py
```python
import time
import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI()


[user].middleware("http")
async def middleware(request: Request, call_next):
    return await call_next(request)


[user].get("/")
def read_root():
    time.sleep(4)
    return {"Hello": "World"}


if __name__ == "__main__":
    uvicorn.run(app="app:app", port=8000)
```
script.py
```python
import requests as requests

r = requests.get(f"http://[ip]:8000", timeout=2)
```

### Description
If you trigger script.py, error will appear.
After upgrade fastapi to 0.70.0 In some requests in our application its apearing this error.  So what we can do? What is problem?
```
ERROR:    Exception in ASGI application
Traceback (most recent call last):
  File "venv/lib/python3.8/site-packages/uvicorn/protocols/http/httptools_impl.py", line 398, in run_asgi
    result = await app(self.scope, self.receive, self.send)
  File "venv/lib/python3.8/site-packages/uvicorn/middleware/proxy_headers.py", line 45, in __call__
    return await self.app(scope, receive, send)
  File "venv/lib/python3.8/site-packages/fastapi/applications.py", line 208, in __call__
    await super().__call__(scope, receive, send)
  File "venv/lib/python3.8/site-packages/starlette/applications.py", line 112, in __call__
    await self.middleware_stack(scope, receive, send)
  File "venv/lib/python3.8/site-packages/starlette/middleware/errors.py", line 181, in __call__
    raise exc
  File "venv/lib/python3.8/site-packages/starlette/middleware/errors.py", line 159, in __call__
    await self.app(scope, receive, _send)
  File "venv/lib/python3.8/site-packages/starlette/middleware/base.py", line 57, in __call__
    task_group.cancel_scope.cancel()
  File "venv/lib/python3.8/site-packages/anyio/_backends/_asyncio.py", line 567, in __aexit__
    raise exceptions[0]
  File "venv/lib/python3.8/site-packages/starlette/middleware/base.py", line 30, in coro
    await self.app(scope, request.receive, send_stream.send)
  File "venv/lib/python3.8/site-packages/starlette/exceptions.py", line 82, in __call__
    raise exc
  File "venv/lib/python3.8/site-packages/starlette/exceptions.py", line 71, in __call__
    await self.app(scope, receive, sender)
  File "venv/lib/python3.8/site-packages/starlette/routing.py", line 656, in __call__
    await route.handle(scope, receive, send)
  File "venv/lib/python3.8/site-packages/starlette/routing.py", line 259, in handle
    await self.app(scope, receive, send)
  File "venv/lib/python3.8/site-packages/starlette/routing.py", line 64, in app
    await response(scope, receive, send)
  File "venv/lib/python3.8/site-packages/starlette/responses.py", line 139, in __call__
    await send({"type": "http.response.body", "body": self.body})
  File "venv/lib/python3.8/site-packages/starlette/exceptions.py", line 68, in sender
    await send(message)
  File "venv/lib/python3.8/site-packages/anyio/streams/memory.py", line 205, in send
    raise BrokenResourceError
anyio.BrokenResourceError
```

### Operating System

Linux

### Operating System Details

_No response_

### FastAPI Version

0.70.0

### Python Version

3.8

### Additional Context

_No response_

## Resolution / Discussion

### Response 1

This looks like a starlette issue: [redacted-github-url]/issues/1284

### Response 2

```
Exception in ASGI application
BrokenResourceError: null
  File "uvicorn/protocols/http/h11_impl.py", line 373, in run_asgi
    result = await app(self.scope, self.receive, self.send)
  File "uvicorn/middleware/proxy_headers.py", line 75, in __call__
    return await self.app(scope, receive, send)
  File "fastapi/applications.py", line 208, in __call__
    await super().__call__(scope, receive, send)
  File "starlette/applications.py", line 112, in __call__
    await self.middleware_stack(scope, receive, send)
  File "starlette/middleware/errors.py", line 181, in __call__
    raise exc
  File "starlette/middleware/errors.py", line 159, in __call__
    await self.app(scope, receive, _send)
  File "starlette/middleware/base.py", line 57, in __call__
    task_group.cancel_scope.cancel()
  File "anyio/_backends/_asyncio.py", line 567, in __aexit__
    raise exceptions[0]
  File "starlette/middleware/base.py", line 30, in coro
    await self.app(scope, request.receive, send_stream.send)
  File "starlette/exceptions.py", line 82, in __call__
    raise exc
  File "starlette/exceptions.py", line 71, in __call__
    await self.app(scope, receive, sender)
  File "starlette/routing.py", line 656, in __call__
    await route.handle(scope, receive, send)
  File "starlette/routing.py", line 259, in handle
    await self.app(scope, receive, send)
  File "starlette/routing.py", line 64, in app
    await response(scope, receive, send)
  File "starlette/responses.py", line 139, in __call__
    await send({"type": "http.response.body", "body": self.body})
  File "starlette/exceptions.py", line 68, in sender
    await send(message)
  File "anyio/streams/memory.py", line 205, in send
    raise BrokenResourceError
```
### Operating System
Linux
### FastAPI Version
0.70.0

### Python Version
3.9.7

### Response 3

I have the same problem, this is my code:

**main.py**
```python
# -*- coding: utf-8 -*-


from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from pony.orm import *

from models_pony.name_basics import NameBasics as pn_name_basics

api = FastAPI() 


[user].middleware('http')
async def process_request(request: Request, call_next):
    return await call_next(request)


[user].get('/namebasics/id/{id}')
async def get_namebasic_by_id(id:int):
    with db_session:
         result = (pn_name_basics[id]).to_dict()
    return JSONResponse(result)



[user].get('/namebasics/ncost/{ncost}')
async def get_namebasic_by_ncost(ncost:str):
    with db_session:
        result = (pn_name_basics.get(ncost=ncost)).to_dict()
    return JSONResponse(result)



[user].get('/namebasics/year/{year}')
async def get_namebasic_by_year(year:str):
    with db_session:
        results = select(p for p in pn_name_basics if p.birth_year == year)[:]
        _results = [i.to_dict() for i in results]
        _results = jsonable_encoder(_results)
    return JSONResponse(_results)



[user].get('/namebasics/yearalive/{yearalive}')
async def get_namebasic_by_yearalive(yearalive:str):
    with db_session:
        results = select(p for p in pn_name_basics if p.birth_year == yearalive and p.death_year is None)[:]
        _results = [i.to_dict() for i in results]
        _results = jsonable_encoder(_results)
    return JSONResponse(_results)
```

**Command terminal test**
```
wrk --duration 20s --threads 2 --connections 5 http://[ip]:8000/namebasics/id/1024
Running 20s test @ http://[ip]:8000/namebasics/id/1024
  2 threads and 5 connections
  Thread Stats   Avg      Stdev     Max   +/- Stdev
    Latency     8.54ms    9.84ms 112.06ms   91.46%
    Req/Sec   289.56    154.88   565.00     59.00%
  11538 requests in 20.05s, 3.66MB read
Requests/sec:    575.56
Transfer/sec:    187.17KB
```

**Error**
```
[2021-10-20 01:50:45 +0000] [5117] [ERROR] Exception in ASGI application
Traceback (most recent call last):
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/uvicorn/protocols/http/httptools_impl.py", line 375, in run_asgi
    result = await app(self.scope, self.receive, self.send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/uvicorn/middleware/proxy_headers.py", line 75, in __call__
    return await self.app(scope, receive, send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/fastapi/applications.py", line 208, in __call__
    await super().__call__(scope, receive, send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/applications.py", line 112, in __call__
    await self.middleware_stack(scope, receive, send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/middleware/errors.py", line 181, in __call__
    raise exc
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/middleware/errors.py", line 159, in __call__
    await self.app(scope, receive, _send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/middleware/base.py", line 57, in __call__
    task_group.cancel_scope.cancel()
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/anyio/_backends/_asyncio.py", line 567, in __aexit__
    raise exceptions[0]
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/anyio/_backends/_asyncio.py", line 604, in _run_wrapped_task
    await coro
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/middleware/base.py", line 30, in coro
    await self.app(scope, request.receive, send_stream.send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/exceptions.py", line 82, in __call__
    raise exc
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/exceptions.py", line 71, in __call__
    await self.app(scope, receive, sender)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/routing.py", line 656, in __call__
    await route.handle(scope, receive, send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/routing.py", line 259, in handle
    await self.app(scope, receive, send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/routing.py", line 64, in app
    await response(scope, receive, send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/responses.py", line 139, in __call__
    await send({"type": "http.response.body", "body": self.body})
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/exceptions.py", line 68, in sender
    await send(message)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/anyio/streams/memory.py", line 205, in send
    raise BrokenResourceError
anyio.BrokenResourceError
[2021-10-20 01:50:45 +0000] [5117] [ERROR] Exception in ASGI application
Traceback (most recent call last):
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/uvicorn/protocols/http/httptools_impl.py", line 375, in run_asgi
    result = await app(self.scope, self.receive, self.send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/uvicorn/middleware/proxy_headers.py", line 75, in __call__
    return await self.app(scope, receive, send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/fastapi/applications.py", line 208, in __call__
    await super().__call__(scope, receive, send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/applications.py", line 112, in __call__
    await self.middleware_stack(scope, receive, send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/middleware/errors.py", line 181, in __call__
    raise exc
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/middleware/errors.py", line 159, in __call__
    await self.app(scope, receive, _send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/middleware/base.py", line 57, in __call__
    task_group.cancel_scope.cancel()
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/anyio/_backends/_asyncio.py", line 567, in __aexit__
    raise exceptions[0]
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/anyio/_backends/_asyncio.py", line 604, in _run_wrapped_task
    await coro
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/middleware/base.py", line 30, in coro
    await self.app(scope, request.receive, send_stream.send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/exceptions.py", line 82, in __call__
    raise exc
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/exceptions.py", line 71, in __call__
    await self.app(scope, receive, sender)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/routing.py", line 656, in __call__
    await route.handle(scope, receive, send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/routing.py", line 259, in handle
    await self.app(scope, receive, send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/routing.py", line 64, in app
    await response(scope, receive, send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/responses.py", line 139, in __call__
    await send({"type": "http.response.body", "body": self.body})
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/exceptions.py", line 68, in sender
    await send(message)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/anyio/streams/memory.py", line 205, in send
    raise BrokenResourceError
anyio.BrokenResourceError
[2021-10-20 01:50:45 +0000] [5116] [ERROR] Exception in ASGI application
Traceback (most recent call last):
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/uvicorn/protocols/http/httptools_impl.py", line 375, in run_asgi
    result = await app(self.scope, self.receive, self.send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/uvicorn/middleware/proxy_headers.py", line 75, in __call__
    return await self.app(scope, receive, send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/fastapi/applications.py", line 208, in __call__
    await super().__call__(scope, receive, send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/applications.py", line 112, in __call__
    await self.middleware_stack(scope, receive, send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/middleware/errors.py", line 181, in __call__
    raise exc
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/middleware/errors.py", line 159, in __call__
    await self.app(scope, receive, _send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/middleware/base.py", line 57, in __call__
    task_group.cancel_scope.cancel()
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/anyio/_backends/_asyncio.py", line 567, in __aexit__
    raise exceptions[0]
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/anyio/_backends/_asyncio.py", line 604, in _run_wrapped_task
    await coro
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/middleware/base.py", line 30, in coro
    await self.app(scope, request.receive, send_stream.send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/exceptions.py", line 82, in __call__
    raise exc
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/exceptions.py", line 71, in __call__
    await self.app(scope, receive, sender)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/routing.py", line 656, in __call__
    await route.handle(scope, receive, send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/routing.py", line 259, in handle
    await self.app(scope, receive, send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/routing.py", line 64, in app
    await response(scope, receive, send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/responses.py", line 139, in __call__
    await send({"type": "http.response.body", "body": self.body})
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/exceptions.py", line 68, in sender
    await send(message)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/anyio/streams/memory.py", line 205, in send
    raise BrokenResourceError
anyio.BrokenResourceError
[2021-10-20 01:50:45 +0000] [5116] [ERROR] Exception in ASGI application
Traceback (most recent call last):
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/uvicorn/protocols/http/httptools_impl.py", line 375, in run_asgi
    result = await app(self.scope, self.receive, self.send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/uvicorn/middleware/proxy_headers.py", line 75, in __call__
    return await self.app(scope, receive, send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/fastapi/applications.py", line 208, in __call__
    await super().__call__(scope, receive, send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/applications.py", line 112, in __call__
    await self.middleware_stack(scope, receive, send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/middleware/errors.py", line 181, in __call__
    raise exc
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/middleware/errors.py", line 159, in __call__
    await self.app(scope, receive, _send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/middleware/base.py", line 57, in __call__
    task_group.cancel_scope.cancel()
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/anyio/_backends/_asyncio.py", line 567, in __aexit__
    raise exceptions[0]
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/anyio/_backends/_asyncio.py", line 604, in _run_wrapped_task
    await coro
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/middleware/base.py", line 30, in coro
    await self.app(scope, request.receive, send_stream.send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/exceptions.py", line 82, in __call__
    raise exc
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/exceptions.py", line 71, in __call__
    await self.app(scope, receive, sender)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/routing.py", line 656, in __call__
    await route.handle(scope, receive, send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/routing.py", line 259, in handle
    await self.app(scope, receive, send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/routing.py", line 64, in app
    await response(scope, receive, send)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/responses.py", line 139, in __call__
    await send({"type": "http.response.body", "body": self.body})
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/starlette/exceptions.py", line 68, in sender
    await send(message)
  File "/lxcshared/benchmark.git/Python/src/.venv/site-packages/anyio/streams/memory.py", line 205, in send
    raise BrokenResourceError
anyio.BrokenResourceError
```

Something that strikes me is that the application does not crash. The error is not displayed if I **remove the middleware** like issues [encode/starlette/issues/1284]([redacted-github-url]/issues/1284) and the performance of the requests is better.

**Test 1**
```
wrk --duration 20s --threads 2 --connections 5 http://[ip]:8000/namebasics/id/1024
Running 20s test @ http://[ip]:8000/namebasics/id/1024
  2 threads and 5 connections
  Thread Stats   Avg      Stdev     Max   +/- Stdev
    Latency     3.42ms    5.01ms  90.24ms   92.50%
    Req/Sec   807.40    461.95     1.66k    54.25%
  32149 requests in 20.02s, 10.21MB read
Requests/sec:   1606.09
Transfer/sec:    522.29KB
```

**Test 2**
```
wrk --duration 20s --threads 2 --connections 5 http://[ip]:8000/namebasics/id/1024
Running 20s test @ http://[ip]:8000/namebasics/id/1024
  2 threads and 5 connections
  Thread Stats   Avg      Stdev     Max   +/- Stdev
    Latency     2.33ms    4.77ms  60.69ms   95.11%
    Req/Sec     1.34k   326.30     1.85k    87.75%
  53350 requests in 20.00s, 16.94MB read
Requests/sec:   2666.88
Transfer/sec:    867.27KB
```

### Operating System

Linux
### Operating System Details

```
lsb_release -a
No LSB modules are available.
Distributor ID:	Ubuntu
Description:	Ubuntu 21.04
Release:	21.04
Codename:	hirsute
```

### FastAPI Version

0.70.0
### Python Version

3.6.12
pypy 7.3.3 with GCC 10.2.1 
### Additional Context

Web server: gunicorn 20.1.0 with worker class uvicorn.workers.UvicornWorker

### Response 4

This is fixed in Starlette v0.17.0, hopefully FastAPI bumps starlette again on next release
