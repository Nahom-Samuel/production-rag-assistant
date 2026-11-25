---
doc_id: fastapi-issue-1664
source_uri: "https://github.com/fastapi/fastapi/issues/1664"
source_group_id: public-issue-1664
title: "Very poor performance does not align with marketing"
---
# Ticket #1664: Very poor performance does not align with marketing

- **Labels:** question, question-migrate
- **Created:** 2020-07-02T04:52:51Z
- **Status:** closed

## User Report

I wanted to check the temperature of this project and so I ran a quick, very simple, benchmark with `wrk` and the default example:

```Python
from fastapi import FastAPI

app = FastAPI()


[user].get("/")
def read_root():
    return {"Hello": "World"}
```

Everything default with wrk, regular Ubuntu Linux, Python 3.8.2, latest FastAPI as of now.

> wrk http://localhost:8000

Uvicorn with logging disabled (obviously), as per the README:

> python3 -m uvicorn fast:app --log-level critical

I get very poor performance, way worse than Node.js and really, really far from Golang:

```
Running 10s test @ http://localhost:8000
  2 threads and 10 connections
  Thread Stats   Avg      Stdev     Max   +/- Stdev
    Latency     1.83ms  365.59us   3.90ms   75.34%
    Req/Sec     2.74k   116.21     2.98k    65.00%
  54447 requests in 10.00s, 7.37MB read
Requests/sec:   5442.89
Transfer/sec:    754.78KB
```

This machine can do 400k req/sec on one single thread using other software, so 5k is not at all fast. Even Node.js does 20-30k on this machine, so this does not align at all with the README:

```
The key features are:

Fast: Very high performance, on par with NodeJS and Go (thanks to Starlette and Pydantic). One of the fastest Python frameworks available.
```

Where do you post benchmarks? How did you come to that conclusion? I cannot see you have posted any benchmarks at all?

Please fix marketing, it is not at all true.

## Resolution / Discussion

### Response 1

If you [read README further]([redacted-github-url]/blob/master/README.md#performance)...

> Independent TechEmpower benchmarks show **FastAPI** applications running under Uvicorn as <a href="https://www.techempower.com/benchmarks/#section=test&runid=7464e520-0dc2-473d-bd34-dbdfd7e85911&hw=ph&test=query&l=zijzen-7" class="external-link" target="_blank">one of the fastest Python frameworks available</a>, only below Starlette and Uvicorn themselves (used internally by FastAPI). (*)
>
> To understand more about it, see the section <a href="https://fastapi.tiangolo.com/benchmarks/" class="internal-link" target="_blank">Benchmarks</a>.

### Response 2

Okay, so taking the source **you** gave me (entirely disregarding my own test), I can read the following:


268 | fastapi | 159,445 | 2.2%
-- | -- | -- | --

199 | uvicorn | 382,930 | 5.2%
-- | -- | -- | --

124 | nodejs | 884,444 | 12.0%
-- | -- | -- | --

27 | fasthttp | 5,962,266 | 81.2%
-- | -- | -- | --

Which is in very stark contrast with the README:

> Very high performance, on par with NodeJS and Go

https://www.collinsdictionary.com/dictionary/english/on-a-par-with

2.2% is not "on par with" 12%. It's like comparing wine with light beer - they are entirely disjoint, you cannot possibly claim light beer gets you as hammered as wine?

And the golang thing.... jeeeez!

### Response 3

[user] Your point might be valid, but I think you might be oversimplifying your tests here. Benchmarks are a tricky thing, but it's important to know what is it that you are comparing.

FastApi is a Web application framework that provides quite a bit over just an application server.

So if you are comparing FastAPI, say, to NodeJs, then the test should be done over a Web Application Framework as NestJS or similar.

Same thing with Golang. the comparison should be against Revel or something like this. 

In [user]'s documentation on benchmarks you can read:

> If you didn't use FastAPI and used Starlette directly (or another tool, like Sanic, Flask, Responder, etc) you would have to implement all the data validation and serialization yourself. So, your final application would still have the same overhead as if it was built using FastAPI. And in many cases, this data validation and serialization is the biggest amount of code written in applications.

https://fastapi.tiangolo.com/benchmarks/

I believe that when the developers say:

> Very high performance, on par with NodeJS and Go

They mean a full application on Golang or NodeJS (on some framework) vs a Full application on FastAPI.

### Response 4

I must agree with [user] that the performance claims are misleading ...I learned it the hard way too. Performance is not really what it claims to be.

Taking another example, the one just serving a chunk of text:

- 5962k req/sec for fasthttp
- 884k req/sec for NodeJS
- 159k req/sec for FastAPI

To boldly state as the first feature "Fast: Very high performance, on par with NodeJS and Go" is well... I guess I don't have to say it. ...It leads to disappointments down the road when you discover the truth.

Probably it would be better to just keep "Among the fastest Python frameworks available" and emphasize on the other good features.
