---
doc_id: fastapi-issue-129
source_uri: "https://github.com/fastapi/fastapi/issues/129"
source_group_id: public-issue-129
title: "Use of socket.io"
---
# Ticket #129: Use of socket.io

- **Labels:** good first issue, question, docs, confirmed, question-migrate
- **Created:** 2019-03-31T07:38:58Z
- **Status:** closed

## User Report

**Description**

How can I use socket.io instead of the plain websocket integration? I guess this is more a question belonging to starlette.

Currently migrating from a flask application using flask-socketio / python-socketio

Any hint is appreciated. Thx.

## Resolution / Discussion

### Response 1

Socket-IO has an ASGI compatible app: https://python-socketio.readthedocs.io/en/latest/server.html#uvicorn-daphne-and-other-asgi-servers

You should be able to mount that app like if it was a FastAPI sub-application: https://fastapi.tiangolo.com/tutorial/sub-applications-proxy/#mount-the-sub-application

### Response 2

Hi,

Also have a question regarding python-socketio, Ive tried:

 ```
sio = socketio.AsyncServer(async_mode='asgi')
sio_asgi_app = socketio.ASGIApp(sio, app)
app.mount("/api/socket.io", sio_asgi_app)
```

Which does indeed seem to work, but only partially. Only GET requests seems to get through 
and POST's are somehow blocked, I get:

```
INFO:uvicorn:('[ip]', 51888) - "GET /api/socket.io/ HTTP/1.1" 200
INFO:uvicorn:('[ip]', 51890) - "POST /api/socket.io/ HTTP/1.1" 405
```
Is there a way to also allow POST on `/api/socket.io/` ?

Thanks

### Response 3

I am unable to get this to work at all, even with the snippet above.

### Response 4

I see, here is my complete example,

```
    app = FastAPI(debug=True)
    sio = socketio.AsyncServer(async_mode='asgi')
    sio_asgi_app = socketio.ASGIApp(sio, app, socketio_path="/api/socket.io")

    app.mount("/api/socket.io", sio_asgi_app)
    sio.register_namespace(ws.ConnectNS('/'))
```

Where the `ws` module contains:
```

class ConnectNS(socketio.AsyncNamespace):
    def on_connect(self, sid, environ):
        logging.debug("Websocket connected %s", sid)

    def on_disconnect(self, sid):
        logging.debug("Websocket disconnected %s" % sid)
```
I then run uvicorn with the `app` object, running it with `sio_asgi_app` works fine but the `FastAPI` app does not receive any traffic.

It seems that the routing mechanism in either FastAPI ot Starlette somehow only allows GET requests, but I might be wrong and I'm maybe doing something else wrong.

[user]: it did not work at all for me either until I noticed that second parameter of `ASGIApp`, which gets me to the currently partially working state ...
