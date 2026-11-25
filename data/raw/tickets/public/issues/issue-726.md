---
doc_id: fastapi-issue-726
source_uri: "https://github.com/fastapi/fastapi/issues/726"
source_group_id: public-issue-726
title: "SQLAlchemy Dependency vs. Middleware vs. scoped_session"
---
# Ticket #726: SQLAlchemy Dependency vs. Middleware vs. scoped_session

- **Labels:** question, question-migrate
- **Created:** 2019-11-22T02:09:06Z
- **Status:** closed

## User Report

The SQLAlchemy library comes with a `scoped_session` object, which effectively allows for thread-safe database sessions. Is there a reason the docs recommend using the dependency method > middleware method > just a `scoped_session` global?

## Resolution / Discussion

### Response 1

I'm not sure about the reasoning behind the doc's reccomendations, but the reason why I'd personally advise against making `scoped_session` global is because it then forces you to also have a global `engine` to bind it to, and global variables in ASGI don't have a well-defined lifetime (see #617). There's also how using dependencies rather than globals mean that all the ressource needed by your route are passed as function parameters, which tends to make testing easier since you can just pass a fake DB session instead of the one you would normally use.

[SQLAlchemy's own doc](https://docs.sqlalchemy.org/en/13/orm/contextual.html#unitofwork-contextual) says `scoped_session` are just one of many ways of handling sessions. From my understanding of how `scoped_session` and sessions work, thread-local sessions might not work that well with FastAPI since Python's coroutines don't have a 1:1 mapping with threads, so I suspect that this could cause some unexpected behavior (though I haven't tried this, I might be wrong).

I personally prefer handling my connections this way:

```py
from typing import Optional, AsyncIterable

from fastapi import Depends, FastAPI
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.engine import Engine as Database

app = FastAPI()

_db_conn: Optional[Database]

[user].on_event("startup")
def open_database_connection_pools():
    global _db_conn
    _db_conn = create_engine(...)

[user].on_event("shutdown")
def close_database_connection_pools():
    global _db_conn
    if _db_conn: _db_conn.dispose()

async def get_db_conn() -> Database:
    assert _db_conn is not None
    return _db_conn

# This is the part that replaces sessionmaker
async def get_db_sess(db_conn = Depends(get_db_conn)) -> AsyncIterable[Session]:
    sess = Session(bind=db_conn)

    try:
        yield sess
    finally:
        sess.close()

[user].get("/")
def foo(db_sess: Session = Depends(get_db_sess)):
    pass
```

The benefits of this approach are:
* You can connect to as many databases as needed, which was a problem for me with the middleware approach, especially when using Flask
* Your DB connections are released at application shutdown instead of garbage collection, which means you won't run into issues if you use `uvicorn --reload`
* Your DB sessions will automatically be closed when the route using as a dependency finishes, so any uncommited operations will be rolled back.
* While testing you can just pass a different Session object so you can write to a test database instead
* When calling that route as a regular function from a different thread (which is a niche case, but it happens), you can pass an existing database session object instead of having the route create a new one.

### Response 2

Thanks for the in depth for response [user]! Those do seem like some good benefits over using `scoped_session`.

One clarification though: you initially mentioned how it's probably better not to have a global database connection, but then your solution is just passing around the connection as a global, no? You add a layer of indirection with the database connection dependency, but I'm not sure I see the benefit of that approach.

### Response 3

> One clarification though: you initially mentioned how it's probably better not to have a global database connection, but then your solution is just passing around the connection as a global, no? You add a layer of indirection with the database connection dependency, but I'm not sure I see the benefit of that approach.

Yeah, I should probably have explained that one a bit more. The important distinction is that while `_db_conn` *lives* in the global scope (mainly because there is nowhere else it could live), it's not *created* in the global scope, nor is it ever accessed directly from the global scope aside from the 3 functions that control it.

To go back to the example I was giving:

```py
_db_conn: Optional[Database]

def open_database_connection_pools():
    global _db_conn
    _db_conn = create_engine(...)

def close_database_connection_pools():
    global _db_conn
    if _db_conn: _db_conn.dispose()

async def get_db_conn() -> Database:
    assert _db_conn is not None
    return _db_conn
```

...these three functions should be the only places where `_db_conn` is ever used directly. If that seems like a convoluted way of doing the same thing as `_db_conn = create_engine(...)` in the global space and calling it a day, the key thing to understand here is that SQLAlchemy's automatic cleanup system works in a WSGI setting (such as when using Flask) because it it set to cleanup whenever the Python interpreter shuts down. Since ASGI is both event-based and async, though, doing it that way in FastAPI could cause you to run into a number of subtle issues (like the `--reload` problem I briefly mentionned where reloading your code would create a new connection engine without closing the first one, meaning any connection the old engine kept open could leak and stay open). This goes double for any sort of global dependency that isn't SQLAlchemy, because while SQLAlchemy's engines and connection wrappers do extremely smart things to ensure that they get cleaned up automatically without the user having to do anything, most objects will not.

This weird pattern with the `startup` and `shutdown` events combined with a global variable is an attempt at combining them into some kind of "context manager" to create dependencies with a setup and teardown phase (something like `get_db_sess`), but meant to last for the application's entire lifetime. Since that's not something FastAPI currently supports (see issue #617), for the time being, I need to use variables declared (not defined) in the global scope to store whatever is initialized by the `startup` event and finalized with the `shutdown` event.

I should specify that in SQLAlchemy's case specifically, this is probably not needed (unless you want to make use of `--reload`), but leaving dependencies open in the global scope had me run into cleanup issues before (especially with async DB connections, which can't asynchoneously close with the Python interpreter because by then the asyncio event loop is most likely gone), so I figure it's a good pattern to use in general.

### Response 4

How about this kind of pattern [redacted-github-url] similar to the way it works in flask?
