---
doc_id: fastapi-issue-12
source_uri: "https://github.com/fastapi/fastapi/issues/12"
source_group_id: public-issue-12
title: "using external oAuth providers"
---
# Ticket #12: using external oAuth providers

- **Labels:** question, docs, confirmed, reviewed, question-migrate
- **Created:** 2019-01-24T13:47:31Z
- **Status:** closed

## User Report

Hi,

First of all, thank you for all the amazing work you've done with FastAPI. I'm just scratching the surface and I'm already amazed by what you're able to do right out of the box.

As for my question, At my institute we use a centralized authentication service for all webapps base on [ORY Hydra]([redacted-github-url]). Is there an easy way built in to integrate an external server to authenticate again and use the token query the API?

Thanks
M

## Resolution / Discussion

### Response 1

To clarify, the app structure should look a bit like this (super simplified)

![image](https://user-images.githubusercontent.com/11850640/51682864-bf11cf80-1fe8-11e9-8d7c-fea1fc3d2801.png)


Cheers
M

### Response 2

Hey [user] ,

This particular set of docs and examples should get you pretty far:

https://fastapi.tiangolo.com/tutorial/security/simple-oauth2/ 
https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/

You also get an interactive way to test all this out too. 
![image](https://user-images.githubusercontent.com/13604961/51725656-9a8e1580-2031-11e9-8042-d4d1ff6601ad.png)
(taken from the docs above)

The only piece missing (I assume, based on  your chart) would be an ```async def``` that implements a request to your external service to check the token and user. If it were me, I'd swap out the parts I need from this guy:

```python
async def get_current_user(token: str = Security(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        token_data = TokenPayload(**payload)
    except PyJWTError:
        raise HTTPException(
            status_code=HTTP_403_FORBIDDEN, detail="Could not validate credentials"
        )

    #use something like requests.get and pass your payload here probably
    user = get_user(fake_users_db, username=token_data.username)
    return user
```


Side note: if you're coming from Django or Flask, most people reuse or enforce auth using the decorator pattern (i.e. [user]_auth). [user] 's examples above show a much easier and traceable way using ```Depends```. It's _**asynchronous time-traveling chain-lightning black magic**_ and it totally rocks imo. I bring this up because you may want to reuse parts of it in your auth flow too.

Hope that helps, but I'll stick around if you run into probs or have more specific questions.

### Response 3

> First of all, thank you for all the amazing work you've done with FastAPI. I'm just scratching the surface and I'm already amazed by what you're able to do right out of the box.

That's awesome to hear [user] !

Also, thanks for taking the time to create the diagram and explain the use case so clearly.

[user] Awesome response! Thanks for sticking around and helping here :smile: :taco: 

> It's **asynchronous time-traveling chain-lightning black magic** and it totally rocks imo.

Loved that, I'm citing it :joy: :grin: 

---

Some more info:

Pretty much what [user] explained.

Let's say the function `get_user` doesn't take the parameters in the example, and actually goes and calls Hydra's [OpenId Connect UserInfo](https://www.ory.sh/docs/next/hydra/sdk/api#openid-connect-userinfo) endpoint, most probably using [Requests](http://docs.python-requests.org/en/master/), and then returns a Pydantic model with the user data (if you use a Pydantic model you can have all the completion, type checks, etc). Then you pretty much have the rest already from those examples.

One little detail: as Requests doesn't use `async` in the current versions, you would declare `def get_current_user` with a normal `def` instead of `async def`.

---

More technical details (this is about to get pretty technical with specs stuff):

Specifically for your use case that is a bit more "elaborate", FastAPI has some other utilities that you can use for advanced OAuth2 flows, that are not in the tutorials but are there available for these cases.

The tutorials use the OAuth2 Password Flow. Which is the one appropriate when the same FastAPI application is the "Authorization Server" and the "Resource Server" (using [OAuth 2.0 spec terms](https://tools.ietf.org/html/rfc6749)). That's the simplest case that works for the simplest/more common scenarios.

In your case, your FastAPI application would be the "Resource Server", but Hydra would be the "Authorization Server".

In this case, you would probably use the "Authorization Code" or the "Impicit" OAuth 2.0 flows.

As Hydra is OpenId Connect compatible, you might want to use [`fastapi.security.open_id_connect_url.OpenIdConnect`]([redacted-github-url]/blob/master/fastapi/security/open_id_connect_url.py#L8).

And instead of using `OAuth2PasswordBearer`, you would use [`OAuth2`]([redacted-github-url]/blob/master/fastapi/security/oauth2.py#L114) directly.

`OAuth2` receives a `flows` parameter with your OAuth 2.0 flows, you can define them as a simple dictionary, but also using the included Pydantic models...

FastAPI, although not documented, includes Pydantic models for the whole OpenAPI 3.0 spec, this might help you if you want to use completion, etc during development. And it includes, of course, all the models for OAuth 2.0 flows, etc. You can use them from here: [redacted-github-url]/blob/master/fastapi/openapi/models.py#L291

There are models for all the OAuth 2.0 flows, also made to match the OpenAPI 3.0 spec (and the way it's sub-divided in sections):

* `OAuthFlowImplicit`: :heavy_check_mark: this is the one where your frontend gets the token directly with the authentication. And then sends it to the FastAPI backend.
* `OAuthFlowPassword`: :x: this probably doesn't apply to you, because the frontend sends the password to Hydra directly, not to FastAPI.
* `OAuthFlowClientCredentials`: :x: I guess this doesn't apply either, as your public frontend is the one authenticating your users, not a secure backend.
* `OAuthFlowAuthorizationCode`: :heavy_check_mark: this is when your frontend gets a "code" that sends to your FastAPI backend, and then your FastAPI backend uses that code with secret client credentials to call Hydra to get a token that it can actually use to perform operations (again calling Hydra) like authenticating and getting user info. This is the most complex flow.

---

All this OAuth 2.0 stuff gets hairy, abstract and not very easy to understand quickly. If you are an expert in OAuth 2.0 with all it covers already (wow, congrats), I'm probably talking (writing) too much already and you know what to do.

But I personally don't know anyone that knows and understands deeply all OAuth 2.0 with all its abstractions, flows, etc. :joy: 

My suggestion is, build something quick that you can throw away using the basic OAuth 2.0 tutorial. Just to get your hands dirty and check that you have the basics working (debug any unrelated errors). This should take you 15 minutes (less?) if you do the OAuth 2.0 tutorial in FastAPI's docs.

Then, after that, use the `OAuthFlowImplicit` (the simplest one that applies for your case).

If needed, then implement the `OAuthFlowAuthorizationCode`, but I think that's not very common.

### Response 4

I guess what I'm wondering, without going too far down the OAuth rabbits hole, is how to enable both a password bearer scheme for local authentication as well as an OpenID Connect scheme for federated authentication.

So for example to let someone login either via Google or local username/password bearer, would I define one `def async` with two token arguments, one based on `OAuth2PasswordBearer` (but that wouldn't raise an error on no token being there), one based on regular OAuth2?
