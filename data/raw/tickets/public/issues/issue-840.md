---
doc_id: fastapi-issue-840
source_uri: "https://github.com/fastapi/fastapi/issues/840"
source_group_id: public-issue-840
title: "Suggest middlwares for oauth2 against external providers"
---
# Ticket #840: Suggest middlwares for oauth2 against external providers

- **Labels:** question, answered, reviewed, question-migrate
- **Created:** 2020-01-09T07:04:43Z
- **Status:** closed

## User Report

### Is your feature request related to a problem

Is your feature request related to a problem? Yes

It is unclear how to integrate an external oauth provider such as Microsoft, Google, Auth0 with FastAPI.

### The solution you would like

A section on the documentation describing how to achieve this, or which libraries do we recommend to do so.

Two examples include [the client from authlib](https://docs.authlib.org/en/stable/client/starlette.html) and [starlette-oauth2-api](https://pypi.org/project/starlette-oauth2-api/).

### Describe alternatives you've considered

PR an implementation to FastAPI. The reason I avoided this is because OAuth is not a thing of FastAPI only, but of a web app in general.

### Additional context

I am the author of starlette-oauth2-api, which we have been using to secure an API of ours against access tokens signed by external providers (multi-tenancy).

## Resolution / Discussion

### Response 1

I personally would welcome a docs PR, and I think the discussion at the end of [redacted-github-url]/pull/797 may be relevant. I think [user] might already be cooking up something along these lines.

### Response 2

Hi All,

I would need it too ;-)
I found a good doc for flask here:
https://realpython.com/flask-google-login/

BR,
George

### Response 3

How to add google auth is explained in this article: 
https://medium.com/data-rebels/fastapi-google-as-an-external-authentication-provider-3a527672cf33

### Response 4

Did not know if this helps but I think this code should run for auth0 + FastAPI (actually I am not able to test it, but i will do asap). I merged the suggestion by auth0 from this site https://auth0.com/docs/quickstart/backend/python/01-authorization#validate-scopes with my implementation from FastAPI that just checks a list of valid tokens. 

First I define all authentication stuff in one python script. Please note that I am just enabled query authentication. 
```
""" functions to connect token validation with auth0 """
import os
import json
from urllib.request import urlopen

from jose import jwt
from typing import Dict
from fastapi.security.api_key import APIKeyQuery
from fastapi import Security

AUTH0_DOMAIN = os.environ['AUTH0_DOMAIN']
API_AUDIENCE = os.environ['API_AUDIENCE']
ALGORITHMS = ["RS256"]

API_KEY_NAME = "access_token"
api_key_query = APIKeyQuery(name=API_KEY_NAME, auto_error=False)


class AuthError(Exception):
    """ Error handling object """
    def __init__(self, error: Dict[str, str], status_code: int):
        self.error = error
        self.status_code = status_code


def auth0_token_authentication(
    token: str = Security(api_key_query)
):
    """ authenticates token parsed via query with auth0 API """
    jsonurl = urlopen("https://" + AUTH0_DOMAIN + "/.well-known/jwks.json")
    jwks = json.loads(jsonurl.read())
    unverified_header = jwt.get_unverified_header(token)
    rsa_key = {}
    for key in jwks["keys"]:
        if key["kid"] == unverified_header["kid"]:
            rsa_key = {
                "kty": key["kty"],
                "kid": key["kid"],
                "use": key["use"],
                "n": key["n"],
                "e": key["e"]
            }
    if rsa_key:
        try:
            payload = jwt.decode(
                token,
                rsa_key,
                algorithms=ALGORITHMS,
                audience=API_AUDIENCE,
                issuer="https://" + AUTH0_DOMAIN + "/"
            )
        except jwt.ExpiredSignatureError:
            raise AuthError({"code": "token_expired",
                             "description": "token is expired"}, 401)
        except jwt.JWTClaimsError:
            raise AuthError({"code": "invalid_claims",
                             "description":
                                 "incorrect claims,"
                                 "please check the audience and issuer"}, 401)
        except Exception:
            raise AuthError({"code": "invalid_header",
                             "description":
                                 "Unable to parse authentication"
                                 " token."}, 401)


        return payload
    raise AuthError({"code": "invalid_header",
                     "description": "Unable to find appropriate key"}, 401)
```
In your app you have to declare an exception handler and add the well known `Depends` hint with the authentication function : 

```
[user].exception_handler(AuthError)
async def unicorn_exception_handler(request: Request, exc: AuthError):
    return JSONResponse(
        status_code=exc.status_code,
        content=exc.error,
    ) 

[user].get("/documentation", tags=["documentation"])
async def get_documentation(api_key: APIKey = Depends(auth0_token_authentication)):
    response = get_swagger_ui_html(openapi_url="/openapi.json", title="docs")
    response.set_cookie(
        API_KEY_NAME,
        value=api_key,
        domain=COOKIE_DOMAIN,
        httponly=True,
        max_age=1800,
        expires=1800,
    )
    return response
``` 

I hope this can help you.
