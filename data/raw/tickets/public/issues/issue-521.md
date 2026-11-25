---
doc_id: fastapi-issue-521
source_uri: "https://github.com/fastapi/fastapi/issues/521"
source_group_id: public-issue-521
title: "msgpack response if client asks for application/x-msgpack"
---
# Ticket #521: msgpack response if client asks for application/x-msgpack

- **Labels:** question, answered, reviewed, question-migrate
- **Created:** 2019-09-11T13:48:25Z
- **Status:** closed

## User Report

hi,
we are in the process of evaling fastapi for a large app migration from flask. Quick question on a very interesting and useful piece of functionality. 
This builds upon the validations you have created for encoding json data and will be very useful for us out-of-the-box.

https://msgpack.org/index.html is an enhancement to json which is highly compressed. There are some benchmarks that show it is as fast as protocol buffers...while making it a drop-in alternative to json. 

msgpack is very important for Asia which are highly internet bandwidth constrained. We are prepared to tradeoff speed in exchange for lesser bandwidth (e.g. http://indiegamr.com/cut-your-data-exchange-traffic-by-up-to-50-with-one-line-of-code-msgpack-vs-json/ )

To be fair, it may be same size as gzipped json responses...but after having done android app deployments over a million devices in the field in asia, we realized that one has to write custom compression/decompression for gzipped json response handling. However msgpack has fairly well supported libraries. 

msgpack is fairly production ready. Lots of downstream python libraries use it in production - [redacted-github-url]

This enhancement request is for fastapi to respond in msgpack if the requesting client ask for the mimetype `application/x-msgpack`. The default behavior continues to be the same as currently.

There is no impact to any client of a fastapi deployment unless they specifically ask for msgpack (in which case, they will get better performance).

I'm also pasting some criticisms of msgpack and comparisons with competing/derived json formats like CBOR

- https://news.ycombinator.com/item?id=14067747
- http://zderadicka.eu/comparison-of-json-like-serializations-json-vs-ubjson-vs-messagepack-vs-cbor/
- https://techtutorialsx.com/2019/06/20/esp32-arduinojson-messagepack-serialization/
- https://gist.github.com/frsyuki/2908191
- https://prataprc.github.io/msgpack-vs-cbor.html

## Resolution / Discussion

### Response 1

[user] 
I think fastapi may actually be relatively well suited to handle this now without modifications.

If your top priority is just reducing bandwidth usage, I think it should be straightforward to implement converting the json responses to msgpack (in the presence of the appropriate mimetype request) as an ASGI middleware. I imagine that would involve parsing the json and dumping it to msgpack format, so would come with some processing overhead. But that overhead would probably be negligible compared to network, especially if bandwidth is the source of the concern.

If you really want to avoid the reparsing, I think this would also be possible by creating a custom starlette response that holds the python dict you want to serialize (rather than encoded json), and adding a middleware that converts responses of that type to a new starlette.Response with msgpack-encoded contents.

If you are serious about this and want/need a little more guidance than provided above, I can put together more of a skeleton implementation.

### Response 2

This might be even easier than I thought.

I'd suggest taking a look at `starlette.responses.JSONResponse` -- it looks like you could pretty easily create a `MsgpackResponse` by defining an appropriate `render` function (e.g., using `msgpack-python`). Then, you could have your endpoints return `msgpack`-encoded data by setting `response_class=MsgpackResponse`. That wouldn't allow for dynamic determination of the response type based on the request, but maybe there is still a way to achieve that...

(Certainly, in the worst case, you could just perform a reparsing of the `JSONResponse` in a middleware.)

### Response 3

[user]
Actually, I got interested in this and was able to throw together a working example -- not quite how I expected it would need to go, and it has some hacks that could probably be removed (maybe would require a feature request or two), but it works:

```python
from typing import Any, Dict, List, Type

import msgpack
from fastapi import FastAPI
from fastapi.routing import APIRoute, get_app
from starlette.background import BackgroundTask
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import request_response
from starlette.testclient import TestClient


class MsgpackResponse(Response):
    media_type = "application/msgpack"

    def render(self, content: Any) -> bytes:
        return msgpack.packb(content)


class MultiResponse(JSONResponse):
    serialization_header = "Accept"
    default_response_class = JSONResponse
    response_class_map: Dict[str, Type[Response]] = {"application/x-msgpack": MsgpackResponse}

    def __init__(
        self,
        content: Any = None,
        status_code: int = 200,
        headers: dict = None,
        media_type: str = None,
        background: BackgroundTask = None,
    ) -> None:
        self.content = content
        self._status_code = status_code
        self._media_type = media_type
        self._background = background
        self.init_headers(headers)

    def for_request(self, request: Request) -> Response:
        serialization_method = request.headers.get(self.serialization_header)
        response_class = self.response_class_map.get(
            serialization_method, self.default_response_class
        )
        return response_class(
            content=self.content,
            status_code=self._status_code,
            headers=self.headers,
            media_type=self._media_type,
            background=self._background,
        )


class MultiAPIRoute(APIRoute):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        if kwargs["response_class"] is JSONResponse:
            kwargs["response_class"] = MultiResponse
        super().__init__(*args, **kwargs)

        # Copied below from the end of the APIRoute init; overwriting the self.app with a modified version
        base_app_func = get_app(
            dependant=self.dependant,
            body_field=self.body_field,
            status_code=self.status_code,
            response_class=self.response_class,
            response_field=self.secure_cloned_response_field,
            response_model_include=self.response_model_include,
            response_model_exclude=self.response_model_exclude,
            response_model_by_alias=self.response_model_by_alias,
            response_model_skip_defaults=self.response_model_skip_defaults,
            dependency_overrides_provider=self.dependency_overrides_provider,
        )

        async def app_func(request: Request) -> Response:
            response = await base_app_func(request)
            if isinstance(response, MultiResponse):
                response = response.for_request(request)
            return response

        self.app = request_response(app_func)


app = FastAPI()
app.router.route_class = MultiAPIRoute


[user].get("/", response_model=List[int])
async def root():
    return [1, 2, 3]


client = TestClient(app)
print(client.get("/").content)
# b'[1,2,3]'

print(client.get("/", headers={"X-Serialization": "msgpack"}).content)
# b'\x93\x01\x02\x03'
```

### Response 4

First I want to thank you for taking the trouble to do this !!
I really appreciate this and have newfound respect for the great community
around fastapi.

I'm still requesting for this to be made a first class feature within
fastapi for the benefit it provides to the larger community

On Fri, 13 Sep, 2019, 04:05 dmontagu, <[email]> wrote:

> [user] <[redacted-github-url]>
> Actually, I got interested in this and was able to throw together a
> working example -- not quite how I expected it would need to go, and it has
> some minor hacks, but it works:
>
> from typing import Any, Dict, List, Type
> import msgpackfrom fastapi import FastAPIfrom fastapi.routing import APIRoute, get_appfrom starlette.background import BackgroundTaskfrom starlette.requests import Requestfrom starlette.responses import JSONResponse, Responsefrom starlette.routing import request_responsefrom starlette.testclient import TestClient
>
> class MsgpackResponse(Response):
>     media_type = "application/msgpack"
>
>     def render(self, content: Any) -> bytes:
>         return msgpack.packb(content)
>
> class MultiResponse(JSONResponse):
>     serialization_header = "X-Serialization"
>     default_response_class = JSONResponse
>     response_class_map: Dict[str, Type[Response]] = {"msgpack": MsgpackResponse}
>
>     def __init__(
>         self,
>         content: Any = None,
>         status_code: int = 200,
>         headers: dict = None,
>         media_type: str = None,
>         background: BackgroundTask = None,
>     ) -> None:
>         self.content = content
>         super().__init__(content, status_code, headers, media_type, background)
>
>     def for_request(self, request: Request) -> Response:
>         serialization_method = request.headers.get(self.serialization_header)
>         response_class = self.response_class_map.get(
>             serialization_method, self.default_response_class
>         )
>         return response_class(
>             content=self.content,
>             status_code=self.status_code,
>             headers=self.headers,
>             media_type=self.media_type,
>             background=self.background,
>         )
>
> class MultiAPIRoute(APIRoute):
>     def __init__(self, *args: Any, **kwargs: Any) -> None:
>         if kwargs["response_class"] is JSONResponse:
>             kwargs["response_class"] = MultiResponse
>         super().__init__(*args, **kwargs)
>
>         # Copied below from the end of the APIRoute init; overwriting the self.app with a modified version
>         base_app_func = get_app(
>             dependant=self.dependant,
>             body_field=self.body_field,
>             status_code=self.status_code,
>             response_class=self.response_class,
>             response_field=self.secure_cloned_response_field,
>             response_model_include=self.response_model_include,
>             response_model_exclude=self.response_model_exclude,
>             response_model_by_alias=self.response_model_by_alias,
>             response_model_skip_defaults=self.response_model_skip_defaults,
>             dependency_overrides_provider=self.dependency_overrides_provider,
>         )
>
>         async def app_func(request: Request) -> Response:
>             response = await base_app_func(request)
>             if isinstance(response, MultiResponse):
>                 response = response.for_request(request)
>             return response
>
>         self.app = request_response(app_func)
>
>
> app = FastAPI()
> app.router.route_class = MultiAPIRoute
>
> [user].get("/", response_model=List[int])async def root():
>     return [1, 2, 3]
>
>
> client = TestClient(app)print(client.get("/").content)# b'[1,2,3]'
> print(client.get("/", headers={"X-Serialization": "msgpack"}).content)# b'\x93\x01\x02\x03'
>
> —
> You are receiving this because you were mentioned.
> Reply to this email directly, view it on GitHub
> <[redacted-github-url]/issues/521?email_source=notifications&email_token=AAASYUZI222CAZKPXVTO65LQJK73JA5CNFSM4IVUIA7KYY3PNVWWK3TUL52HS4DFVREXG43VMVBW63LNMVXHJKTDN5WW2ZLOORPWSZGOD6TOU3A#issuecomment-531032684>,
> or mute the thread
> <[redacted-github-url]/AAASYUZBI3NJGYZU6MJ4UGLQJK73JANCNFSM4IVUIA7A>
> .
>
