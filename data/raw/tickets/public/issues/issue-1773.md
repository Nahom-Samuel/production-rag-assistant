---
doc_id: fastapi-issue-1773
source_uri: "https://github.com/fastapi/fastapi/issues/1773"
source_group_id: public-issue-1773
title: "Automatically support HEAD method for all GET routes, as Starlette does"
---
# Ticket #1773: Automatically support HEAD method for all GET routes, as Starlette does

- **Labels:** feature, confirmed, reviewed
- **Created:** 2020-07-22T20:39:13Z
- **Status:** closed

## User Report

### First check

* [x] I added a very descriptive title to this issue.
* [x] I used the GitHub search to find a similar issue and didn't find it.
* [x] I searched the FastAPI documentation, with the integrated search.
* [x] I already searched in Google "How to X in FastAPI" and didn't find any information.
* [x] I already read and followed all the tutorial in the docs and didn't find an answer.
* [x] I already checked if it is not related to FastAPI but to [Pydantic]([redacted-github-url]).
* [x] I already checked if it is not related to FastAPI but to [Swagger UI]([redacted-github-url]).
* [x] I already checked if it is not related to FastAPI but to [ReDoc]([redacted-github-url]).
* [x] After submitting this, I commit to:
    * Read open issues with questions until I find 2 issues where I can help someone and add a comment to help there.
    * Or, I already hit the "watch" button in this repository to receive notifications and I commit to help at least 2 people that ask questions in the future.
    * Implement a Pull Request for a confirmed bug.

### Example

Here's a self-contained [minimal, reproducible, example](https://stackoverflow.com/help/minimal-reproducible-example) with my use case:

```Python
from fastapi import FastAPI
import pytest
from fastapi.testclient import TestClient

app = FastAPI()

[user].get("/")
def read_root():
    return {"Hello": "World"}

client = TestClient(app)

def test_index_head():
    response = client.head("/")
    assert response.status_code == 200
```

### Description

* The above test fails because the HEAD request returns a 405.
* This is counterintuitive.

### The solution you would like

* To better support the HTTP standard, all routes that handle GET methods should automatically handle HEAD methods, too.
* This is similar to what Starlette's router already does: [redacted-github-url]/issues/45
* This should happen without requiring the developer to do any additional work.

### Describe alternatives you've considered

* It's currently possible to do this manually by adding `[user].head` and a helper method for each route, but it's cumbersome:

```
[user].head("/")
def read_root_head():
    return Response()
```

* It could also be done using middleware, but that would incur a performance overhead.

### Environment

* OS: [e.g. Linux / Windows / macOS]: Linux
* FastAPI Version [e.g. 0.3.0]: 0.60.1
* Python version: 3.8.5
