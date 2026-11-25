---
doc_id: fastapi-issue-504
source_uri: "https://github.com/fastapi/fastapi/issues/504"
source_group_id: public-issue-504
title: "Dependency Injection - Singleton?"
---
# Ticket #504: Dependency Injection - Singleton?

- **Labels:** question, question-migrate
- **Created:** 2019-09-04T13:36:02Z
- **Status:** closed

## User Report

**Don't you think the dependency injection framework needs a singleton type?**

I checked the documentation and as I can see there is no option for creating a class as a singleton. If I want to pass in a class as a dependency it will be created every time. So a feature to create singleton and if that already exists just pass it in as a dependency would be great. Because if you create a huge dependency tree than you have to specify one-by-one to make singletons. 

Maybe I missed something how to do that but if not that could be a new feature.

## Resolution / Discussion

### Response 1

I think the easiest way to achieve this would be to put a `functools.lru_cache` on a function that returns an instance of the class, and use that as your dependency. Would that work for you?

If that doesn’t work for you there may be another (related) approach that does (likely involving the metaclass), but I don’t see why this should be a fastapi feature if you can just make the class itself a singleton.

### Response 2

can't remember for certain but I thought [user] had implemented a cache mechanism for dependencies where it's called only once, am I confused ?

### Response 3

seems like it's in [0.28]([redacted-github-url]/releases/tag/0.28.0) is there a difference with what you want to achieve ? I may have misunderstood the goal obviously, but it seems like it's called once already

### Response 4

[user] My interpretation was that [user] wanted it to be a singleton across multiple requests (i.e., the state is shared across all requests); the caching mechanism just prevents the dependency from being called multiple times within the *same* request.
