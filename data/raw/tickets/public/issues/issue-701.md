---
doc_id: fastapi-issue-701
source_uri: "https://github.com/fastapi/fastapi/issues/701"
source_group_id: public-issue-701
title: "Provide timing data for things FastAPI does outside of user code"
---
# Ticket #701: Provide timing data for things FastAPI does outside of user code

- **Labels:** feature, question, investigate, reviewed, question-migrate
- **Created:** 2019-11-10T23:29:55Z
- **Status:** closed

## User Report

**Is your feature request related to a problem? Please describe.**
I currently find myself using FastAPI as an API frontend for a database running queries of varying levels of complexity that usually return fairly large quantities of data. The problem I have is that, when attempting to figure out why an API request is taking time to respond, there's a lot going on outside of what fencing the code inside your route with the usual `time_start = time.time()`, `time_delta = time.time() - time_start` won't tell you.

In your average FastAPI application, there's 4 main causes for slowdowns:
* Endpoint code running (app)
* Waiting for the database (io)
* Data validation (pydantic)
* Data serialization (json/ujson)

Of those 4, only the first two are actually part of the user code, the other two are handled behind the scenes by FastAPI. If I'm testing a route that's returning 50MBs of JSON (for whatever reason), it's actually rather tricky to determine whether switching from `json` to `ujson` or `orjson` will have any performance benefit or if the slowdown is coming from Pydantic choking on the sheer amount of data being fed to it or the database being slow.

**Describe the solution you'd like**
Given FastAPI is performing operations outside of what the user can observe or measure, it should probably expose timing data for those things in some way (especially validation and serialization, since I doubt routing is going to factor a lot in the processing time). I don't know how the implementation should go, though, given any middleware is only going to receive a Starlette `Response` object and FastAPI probably shouldn't be doing this sort of thing automatically anymore than it does with CORS. The `Response` object could probably be extended in some way to contain some sort of `timing` dict, though that's sure to cause all sorts of compatibility issues, so I don't know whether that can be done without some upstream work with Starlette.

**Describe alternatives you've considered**
I was initially trying to write a middleware for this, but python's own `cProfile` is limited to text file export, so processing the data in Python becomes an extra hurdle, if the format is even stable enough for that. Without using a profiler, ASGI middlewares simply don't have access to timing information for the app besides the total time spent `await`ing the callable.

**Additional context**
The recently introduced [`Server-Timing`](https://w3c.github.io/server-timing/#the-server-timing-header-field) HTTP header seems like a perfect way to push coarse profiling information to make debugging those cases somewhat easier, especially given how it's [supported in the Chrome devtools](https://twitter.com/paul_irish/status/829090506084749312) and that [Firefox support for it is just around the corner](https://bugzilla.mozilla.org/show_bug.cgi?id=1403051). That's probably beyond the scope of that issue, though.

## Resolution / Discussion

### Response 1

A couple tangential profiling-related notes that may be of interest to anyone working with "50MBs of JSON"-sized payloads:
<details>
    <summary>Click to expand</summary>

* Serialization may *also* involve two (potentially very costly!) steps: 1) if specifying a `response_model`, where the returned data is parsed into the `response_model`, and 2) in all cases unless you return a `Response` directly, where `fastapi.encoders.jsonable_encoder` is used to convert your output to json.
    * For payloads with long lists or dicts with many keys this function call is not cheap, and unless you return a `Response` or one of its subclasses from your endpoint, in most cases, the cost of `jsonable_encoder` will probably dwarf the call to `json.dumps` or faster alternatives from other packages.
* For faster creation of pydantic model instances, consider using `BaseModel.construct` if you *know* the input data doesn't require parsing (e.g., whenever you perform the instantiation yourself in a type-safe way, rather than relying on fastapi's parsing machinery).
    * I profiled this method at ~30-40x faster than calls to `BaseModel.__init__`, even for relatively small payloads.
    * The API is a little awkward in pydantic v0.32.2 since you have to pass the values as a dict (and have to specify the fields set), but starting in v1 it has the same API as the `__init__` calls and is even type-checked by the pydantic mypy plugin (a good reason for FastAPI to update to pydantic v1 as soon as possible!).
</details>

-----

Addressing the main point brought up in this issue, I think it might be worth looking into [yappi]([redacted-github-url]) -- if you look at the docs for the [get_func_stats]([redacted-github-url]/blob/master/doc/api.md#get_func_statsfilternone) function and the [YFuncStat]([redacted-github-url]/blob/master/doc/api.md#yfuncstat) class, it looks like it should be relatively easy to package up the profiling results inside an ASGI middleware. (Also, for what it's worth, it has built-in support in PyCharm.)

I'm not very familiar with the `Server-Timing` header, but based on a quick skim of the linked docs, it seems that such a yappi ASGI middleware could return Server-Timing headers for each of its YFuncStat instances, presumably with some (configurable) filtering and formatting. (Obviously it could also just log the results to the console.)

### Response 2

> A couple tangential profiling-related notes that may be of interest to anyone working with "50MBs of JSON"-sized payloads:

Ah, that's interesting, I'd usually just build my own `RawJSONResponse` class and handle json conversion on my own so I could bypass Pydantic entirely, but this is certainly much cleaner if you trust your input source.

> Addressing the main point brought up in this issue, I think it might be worth looking into [yappi]([redacted-github-url]) -- if you look at the docs for the [get_func_stats]([redacted-github-url]/blob/master/doc/api.md#get_func_statsfilternone) function and the [YFuncStat]([redacted-github-url]/blob/master/doc/api.md#yfuncstat) class, it looks like it should be relatively easy to package up the profiling results inside an ASGI middleware. (Also, for what it's worth, it has built-in support in PyCharm.)
> 
> I'm not very familiar with the `Server-Timing` header, but based on a quick skim of the linked docs, it seems that such a yappi ASGI middleware could return Server-Timing headers for each of its YFuncStat instances, presumably with some (configurable) filtering and formatting. (Obviously it could also just log the results to the console.)

Thanks for pointing out yappi. I've tried the middleware solution with it, and while it's working well enough, it runs into the issue where, since profiling is global, if a route is called while another one is running, the profiler gets confused and the resulting profiling data will be incorrect or missing.

```py
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
from starlette.requests import Request

import fastapi
import json
import sqlalchemy

import yappi

class BenchMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        yappi.start()
        response = await call_next(request)
        yappi.stop()

        #yappi.get_func_stats().sort('ttot', sort_order="desc").print_all() # All time

        db_exec_time = yappi.get_func_stats(dict(name=sqlalchemy.engine.base.Engine.execute.__qualname__))
        #db_fetch_time = yappi.get_func_stats(dict(name=sqlalchemy.engine.result.ResultProxy.fetchone.__qualname__))
        pydantic_time = yappi.get_func_stats(dict(name=fastapi.routing.serialize_response.__qualname__))
        render_time = yappi.get_func_stats(dict(name=response.render.__qualname__))

        server_timing = []

        if not db_exec_time.empty():
            server_timing.append(f"db_exec;dur={(db_exec_time.pop().ttot * 1000):.3f}")

        if not pydantic_time.empty():
            server_timing.append(f"pydantic;dur={(pydantic_time.pop().ttot * 1000):.3f}")

        if not render_time.empty():
            server_timing.append(f"render;dur={(render_time.pop().ttot * 1000):.3f}")

        yappi.clear_stats()
        response.headers["Server-Timing"] = ','.join(server_timing)
        return response
```

Because of that, I doubt that can be "correctly realized" on an async framework like FastAPI using a regular profiler, since I'd ideally want to leave this sort of performance collection online to facilitate performance analysis in real-world use cases.

`Server-Timing` is working as I'd hoped, though.

![image](https://user-images.githubusercontent.com/516999/68608734-9b3d4e80-0481-11ea-82d2-890dbfbeeca8.png)

### Response 3

Haha, that's some heavy pydantic!

Yappi is able to track threads appropriately; I'm wondering if there is a way to use async contextvars in python 3.7 to achieve similar functionality. I'll look into it.

### Response 4

Aha! It looks like you can override the context id callback with yappi!

See here: [redacted-github-url]/blob/master/yappi.py#L938

I think we could use a contextvar for this and should be able to get proper per-request profiling! (In Python >=3.7)
