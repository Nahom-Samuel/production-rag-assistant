---
doc_id: fastapi-issue-270
source_uri: "https://github.com/fastapi/fastapi/issues/270"
source_group_id: public-issue-270
title: "Are there plans to make class-based-views a first-class feature?"
---
# Ticket #270: Are there plans to make class-based-views a first-class feature?

- **Labels:** question, question-migrate
- **Created:** 2019-05-29T01:24:48Z
- **Status:** closed

## User Report

**Description**

Hi [user]! First off kudos on FastAPI, beautiful stuff. My team (about a dozen backenders, pinging one here [user]) are in the midst of porting out Py2 services to Py3 and thought it'd be a good time to move away from Flask and Flask-RESTful and into something that makes better use of the Py3 features (predominantly async). Thus far FastAPI/Starlette is the top contender but the one feature we're missing the most is class-based-views (CBVs) as opposed to the defacto function-based-views (FBVs). Thus we were wondering if there's any plans to introduce CBVs as a first-class feature in FastAPI.

While we know Starlette plays well with CBVs we looove the automagical features FastAPI offers like validation, OpenAPI generation, etc, things we had to do in very round-about ways prior.

Way we see it CBVs have the following primary perks:
- Centralised routing since you tend to declare the different routes in one place, typically after instantiating the application.
- Code reusability since you can easily do OOP and inherit (eg through mixins) or compose common functionality around.
- Would make it much easier to port existing CBVs to FastAPI since we'd be coming from Flask-RESTful.

Thus far we've found we can 'hack' CBVs into FastAPI as such:

```
from typing import Dict

import fastapi
from starlette.endpoints import HTTPEndpoint

from app.services.api.models import Something


app = fastapi.FastAPI(debug=True)


class ResourceRoot(HTTPEndpoint):
    def get(self):
        # do stuff


class ResourceSomething(HTTPEndpoint):

    def get(self, some_id: str) -> Dict:
        # do stuff

    def post(self, something: Something) -> None:
        # do stuff


resource_root = ResourceRoot(scope={"type": "http"})
resource_something = ResourceSomething(scope={"type": "http"})
app.add_api_route(
    path="/",
    endpoint=resource_root.get,
    methods=["GET"],
)
app.add_api_route(
    path="/something",
    endpoint=resource_something.post,
    methods=["POST"]
)
app.add_api_route(
    path="/something/{some_id}",
    endpoint=resource_something.get,
    methods=["GET"]
)
```

and as far as we can tell we're maintaining the FastAPI fanciness but it might be a little confusing for our devs. Is there a better way to do this?

## Resolution / Discussion

### Response 1

I also want this feature. Great, support!

### Response 2

FWIW, I'm looking for this feature because I have a HTTP header I need to pass through to external APIs - right now I'm passing it through a bunch of different functions, would be nice to have a class so I can just do `self.my_header = whatever` and just pass in `self.my_header` where I need to.

### Response 3

[user] wouldn't a middleware make more sense there?

### Response 4

[user] it was my first thought, but I don't only need to replicate the header on the response, but also to other requests to external services I'm making.
