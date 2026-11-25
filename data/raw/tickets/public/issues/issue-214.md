---
doc_id: fastapi-issue-214
source_uri: "https://github.com/fastapi/fastapi/issues/214"
source_group_id: public-issue-214
title: "How to bridge Pydantic models with SQLAlchemy?"
---
# Ticket #214: How to bridge Pydantic models with SQLAlchemy?

- **Labels:** question, question-migrate
- **Created:** 2019-05-10T17:00:48Z
- **Status:** closed

## User Report

**Description**

Up until database interaction is introduced, the tutorial for FastAPI uses pydantic models for everything, such as this example in [the sextion on Extra Models](https://fastapi.tiangolo.com/tutorial/extra-models/) :

```python
class UserOut(BaseModel):
    username: str
    email: EmailStr
    full_name: str = None


class UserInDB(BaseModel):
    username: str
    hashed_password: str
    email: EmailStr
    full_name: str = None
```

This alows for the "database model" to have private data which will not be exposed through the API. Later, in [the section on security](https://fastapi.tiangolo.com/tutorial/security/simple-oauth2/), a similar trick is used, but this time using inheritance to stack the two models (which I find makes the return-casting used by some functions better encoded in the type system).

```py
class User(BaseModel):
    username: str
    email: str = None
    full_name: str = None
    disabled: bool = None


class UserInDB(User):
    hashed_password: str
```

```py
def get_db_user() -> UserInDB:
    return UserInDB(
        username="johndoe", full_name="John Doe",
        email="[email]",
        hashed_password="fakehashedsecret",
        disabled=False
    )

def get_user() -> User:
    return get_db_user()
```

However, when [proper databases are introduced](https://fastapi.tiangolo.com/tutorial/sql-databases/), those Pydantic models are dropped in favor of a single SQLAlchemy ORM model, with no effort to bridge the two parts. And while one could see this as the SQLAlchemy models completely superseding the Pydantic models, [the fullstack demo app]([redacted-github-url]) appears to [actually use both]([redacted-github-url]/blob/ecd634e49715bb57fdfeb35b9dba21a6e94cf012/%7B%7Bcookiecutter.project_slug%7D%7D/backend/app/app/api/api_v1/endpoints/login.py#L13-L16), so there appears to be value in attempting to use them together, something which the documentation doesn't seem to address.

So can/should Pydantic and SQLAlchemy models be used together? If they are, how is one meant to connect the two together and can this still be done while maintaining some kind of type hierarchy?

## Resolution / Discussion

### Response 1

From what I can tell, there is no problem using both pydantic models and SQLAlchemy models, and if you want to use sqlalchemy as your ORM you will *need* to use both.

I've found this a little frustrating because, at least in my experience, it leads to lots of similarly-named objects and repetition of definitions, and frequent translation between the types depending on how you are using them. [user] I would be interested if you have any suggestions for design patterns that would reduce the amount of "translation" code associated with having separate pydantic and sqlalchemy models.

More generally, I would be interested to hear if anyone has found a clean approach to bridging the gap between pydantic and a database, especially if it integrates nicely with an asynchronous database driver (I've been using ([encode/databases]([redacted-github-url])), which only supports SQLAlchemy core,  not the ORM). In particular, it would be nice if I only had to create a single class for each conceptual model (I'd be okay with separate classes for pydantic and the orm as long as they could be derived from a common root).

My current approach has been to create a container class that holds references to the database table and the appropriate creation/in-db pydantic models (similar to UserCreate and UserInDB from the docs), and has a variety of generic classmethods for CRUD that make use of the creation/in-db types for input / return, but it still feels like a hack.

### Response 2

Hi [user] , 

I am interested in your 'hack' 😄 Could you share some code sample ?

On my side, I find it useful to split the models used for frontend interaction (Pydantic) from those used for the DB interaction and business logic (SQLAlchemy).

I have therefore followed the scaffold from [redacted-github-url], with some repetition between models and db_models. But again, I am fine with it since it adresses different purpose. The point where repetition becomes to cumbersome is the crud layer, where you basically have to copy-paste again and again the same pieces of code. I have made a PR to try to reduce this friction: [redacted-github-url]/pull/23

I am curious to see how this goes along with [user] approach...

By the way, fastapi takes care to translate SQLAlchemy models to pydantic ones on the api endpoint layer, with two limitations I have found so far on JSON fields (see [redacted-github-url]/issues/211 for details) and Enum fields in a specific use case (see [redacted-github-url]/issues/196)

### Response 3

So, Pydantic and SQLAlchemy are separated. Pydantic is used for documentation, validation, and data serialization. SQLAlchemy for SQL ORM stuff.

FastAPI is not coupled with any DB, so, SQLAlchemy is optional.

If you don't care about having documentation, validation, and serialization, you don't need to use Pydantic, you could return SQLAlchemy models directly. They would be converted to JSON in a "best-effort" way.

If you want both, for now, you have to write both.

I agree I don't like the duplication of properties in classes. But there's still no way to automatically generate one from the other.

That's a good candidate for a third-party package, that generates Pydantic models from SQLAlchemy models (or other ORMs) automatically. But it doesn't exist yet. There are some attempts at doing [something similar]([redacted-github-url]) but I don't know a complete solution yet. Hopefully, someone will build it (or I'll do it later).

---

For now, I'll take it as a request to update the docs clarifying the use of both Pydantic and SQLAlchemy at the same time.

### Response 4

If you want another inspiration there's also [redacted-github-url]
