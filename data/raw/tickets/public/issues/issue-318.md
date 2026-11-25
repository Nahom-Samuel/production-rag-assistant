---
doc_id: fastapi-issue-318
source_uri: "https://github.com/fastapi/fastapi/issues/318"
source_group_id: public-issue-318
title: "Using pydantic models for GET request query params? Currently not possible, have to use dataclasses or normal classes."
---
# Ticket #318: Using pydantic models for GET request query params? Currently not possible, have to use dataclasses or normal classes.

- **Labels:** question, question-migrate
- **Created:** 2019-06-17T12:36:23Z
- **Status:** closed

## User Report

**Description**

Is there a way to use pydantic models for GET requests? I would like to have a similar interface for both query params and for the body. So for instance, an example could look like this:

```
class PingArgs(BaseModel):
    """Model input for PingArgs."""

    dt: datetime.datetime = ...
    to_sum: List[int] = ...

    [user]("dt", pre=False, always=True, whole=True)
    def validate_dt(cls, v, values):
        """Validate dt."""
        parsed_dt = v.replace(tzinfo=None)
        return parsed_dt

[user].get("/ping", tags=["basic"])
def ping(args: PingArgs, request: Request):
    """Example."""
    return JSONResponse(
        status_code=starlette.status.HTTP_200_OK,
        content={"detail": "pong", "dt": args.dt.isoformat() "summed": sum(x for x in args.to_sum)},
    )
```

Where as, right now I think you would have to do something like this:

```
[user].get("/ping", tags=["basic"])
def ping(dt: datetime.datetime = Query(None), to_sum: List[int] = Query(None), request: Request):
    """Example."""
    parsed_dt = dt.replace(tzinfo=None)
    
    return JSONResponse(
        status_code=starlette.status.HTTP_200_OK,
        content={"detail": "pong", "dt": dt.isoformat() "summed": sum(x for x in to_sum)},
    )
```

Hope this can be clarified.

## Resolution / Discussion

### Response 1

[user] the problem is that GET operations don't have a body: https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/GET

The Pydantic body you are defining in the first example is not equivalent to the query parameters in the second.

That Pydantic model would require a JSON body with something like:

```JSON
{
  "dt": "2019-06-20T01:02:03+05:00",
  "to_sum": [2, 3, 4]
}
```

But what you can do, to avoid having to put all the parameters in each path operation, is to create a dependency, it would require the query parameters as you have them, and then you can put them in a Pydantic model with the shape you want, and it would return that Pydantic model.

Or even shorter, you can create a class dependency, check a very similar example in the docs: https://fastapi.tiangolo.com/tutorial/dependencies/classes-as-dependencies/

### Response 2

[user] 
It would not be a body, it would just be GET parameters as defined in a model. For instance, I come from the perspective of Flask and webargs, where you can define a 'model' and use that with the same interface for both GET and POST parameters, see for instance here:

[redacted-github-url]/blob/dev/examples/flask_example.py#L23-L34

That is not a body, but rather it puts the GET query parameters into a model.

I'll look into dependencies, but I hope you'll consider the above.

### Response 3

Dependencies might work, is there any reason why we couldn't use a pydantic class as a dependency?

### Response 4

[user] I think you may have misunderstood the get parameter.

why it not use a pydantic class as a dependency?

I think that:

* first of all, you must to know the query parameters are dynamic. for example:
```
http://www.localhost.com?q=1&page=1&pageSize=1&field='name'
```
Let's think about it. if use pydantic class, we should define the model. maybe like this:
```
class QueryArgs(BaseModel):
    q: int = ...
    page: int  = ...
    pageSize: int  = ... 
    field: string = ...
```
ok,  all the parameters are defined in the model.

However,  In practice,  you will find that one request only need two field, such as page and pageSize, 

Supposing the ```page``` range is 1-100, ```pageSize``` range is 1 - 100. 

So if I request the ```pageSize``` is -1, it will throw error.  however the  “-1 ”  represents no need for paging. 

So I must remove the field from the model. 

There are many more examples.

* More flexible and clarity. I can choice any field to check. because I only need to add field to the function as the params. you don't need to get the field from the object and can avoid the repeat the work.

----

To make a long story short, I think the code design style is better than use the  ```pydantic model```  and more suitable for get parameters.
