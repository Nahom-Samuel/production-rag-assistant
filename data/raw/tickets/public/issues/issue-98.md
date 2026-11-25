---
doc_id: fastapi-issue-98
source_uri: "https://github.com/fastapi/fastapi/issues/98"
source_group_id: public-issue-98
title: "Websocket Routes Only Work on FastAPI, not APIRouter"
---
# Ticket #98: Websocket Routes Only Work on FastAPI, not APIRouter

- **Labels:** bug, reviewed
- **Created:** 2019-03-24T01:51:32Z
- **Status:** closed

## User Report

**Describe the bug**
Websocket routes appear to only work on the main FastAPI object, not on APIRouter objects.  When the same function is copied from a FastAPI object to an APIRouter object instead of working properly it just throws a 403.

**To Reproduce**
Steps to reproduce the behavior:
1. The following works as expected:
```python
from fastapi import FastAPI
app = FastAPI()

[user].websocket_route("/hello")
async def hello(websocket):
    await websocket.accept()
    await websocket.send_text("Hello!")
    response = await websocket.receive_text()
    print(response)
    await websocket.close()
    print("Closed")
```
2. Moving `hello` to an APIRouter fails:
```python
# main.py
from fastapi import FastAPI
import other
app = FastAPI()
app.include_router(other.router)
```

```python
# other.py
from fastapi import APIRouter
router = APIRouter()

[user].websocket_route("/routerhello")
async def hello(websocket):
    await websocket.accept()
    await websocket.send_text("Router Hello!")
    response = await websocket.receive_text()
    print(response)
    await websocket.close()
    print("Router Closed")
```
**Expected behavior**
I expect a websocket route to work on both a FastAPI and APIRouter object.

**Screenshots**
Not applicable.

**Environment:**
 - OS: macOS 10.14.3
 - FastAPI Version: 0.9.0

- Python version, get it with: 3.7.2

**Additional context**
Testing websocket client side with `websocat`.

## Resolution / Discussion

### Response 1

Thanks for the report!

It was fixed by [user] in PR [redacted-github-url]/pull/100.

It is available in FastAPI verson `0.10.0`. :tada: :rocket:

### Response 2

Just tested it out!  I'm impressed at how quickly that was fixed, thanks!

### Response 3

Awesome! Kudos to [user] for his work 😀🍰🌮

Thanks [user] for reporting back and closing the issue.

### Response 4

Is there a chance that something brought this issue back? Or it might be related to Python 3.6.8?

I find the same bug in this minimal example where only the second websocket fails:
```python
from fastapi import FastAPI
from fastapi.testclient import TestClient
from fastapi.websockets import WebSocket
from fastapi import APIRouter 

app = FastAPI()
router = APIRouter(prefix="/test")
app.include_router(router)


[user].websocket_route("/ws")
async def websocket(websocket: WebSocket):
    await websocket.accept()
    await websocket.send_json({"msg": "Hello WebSocket"})
    await websocket.close()


[user].websocket_route("/ws")
async def websocket(websocket: WebSocket):
    await websocket.accept()
    await websocket.send_json({"msg": "Hello WebSocket 2"})
    await websocket.close()


def test_websocket():
    client = TestClient(app)
    with client.websocket_connect("/ws") as websocket:
        data = websocket.receive_json()
        assert data == {"msg": "Hello WebSocket"}


def test_websocket2():
    client = TestClient(app)
    with client.websocket_connect("/test/ws") as websocket:
        data = websocket.receive_json()
        assert data == {"msg": "Hello WebSocket 2"}

```

Error log:
```
def test_websocket2():
        client = TestClient(app)
>      with client.websocket_connect("/test/ws") as websocket:

/opt/conda/envs/build_env/envs/run_env/lib/python3.6/site-packages/starlette/testclient.py:444: in websocket_connect
super().request("GET", url, **kwargs)
/opt/conda/envs/build_env/envs/run_env/lib/python3.6/site-packages/requests/sessions.py:542: in request
resp = self.send(prep, **send_kwargs)
/opt/conda/envs/build_env/envs/run_env/lib/python3.6/site-packages/requests/sessions.py:655: in send
r = adapter.send(request, **kwargs)
/opt/conda/envs/build_env/envs/run_env/lib/python3.6/site-packages/starlette/testclient.py:145: in send
session = WebSocketTestSession(self.app, scope)
/opt/conda/envs/build_env/envs/run_env/lib/python3.6/site-packages/starlette/testclient.py:278: in __init__
self._raise_on_close(message)
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
self = <starlette.testclient.WebSocketTestSession object at 0x7f7cbc689c50>
message = {'code': 1000, 'type': 'websocket.close'}
def _raise_on_close(self, message: Message) -> None:
        if message["type"] == "websocket.close":
>           raise WebSocketDisconnect(message.get("code", 1000))
E           starlette.websockets.WebSocketDisconnect: 1000

```

Environment:
 - OS: Amazon Linux Workspace

 - FastAPI Version: 0.63.0

 - Python version: 3.6.8

Thank you for the attention.
