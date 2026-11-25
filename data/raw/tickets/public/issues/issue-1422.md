---
doc_id: fastapi-issue-1422
source_uri: "https://github.com/fastapi/fastapi/issues/1422"
source_group_id: public-issue-1422
title: "Using MQTT with FastAPI"
---
# Ticket #1422: Using MQTT with FastAPI

- **Labels:** question, question-migrate
- **Created:** 2020-05-17T09:26:02Z
- **Status:** closed

## User Report

### First check

* [x] I used the GitHub search to find a similar issue and didn't find it
* [x] I searched the FastAPI documentation, with the integrated search.
* [x] I already searched in Google "How to X in FastAPI" and didn't find any information.

### Description: How can I receive MQTT with fastAPI?

MQTT is used often in IoT. It is much lighter than HTTP and is build on top of TCP. It can also use a WebSocket transport layer.

I can think of the following options and would be interested to hear what you think.

#### 1. Use Flask middleware

Flask has support for MQTT routes, so I could follow the instructions here to implement Flask middleware, https://fastapi.tiangolo.com/advanced/wsgi/#using-wsgimiddleware, however I don't know if this works in general for any protocol (HTTP, MQTT, WS etc.) of if it only routes HTTP.

#### 2. Use RabbitMQ

[RabbitMQ](https://www.rabbitmq.com/mqtt.html) has support for MQTT. But I'm unsure how I would integrate this with FastAPI. It would not be appropriate to use a background task, https://fastapi.tiangolo.com/tutorial/background-tasks/ because these are tasks that fired off after returning a response. Probably I would need to use an asyncio.Queue and call API methods manually when an event arrives.

#### 3. Use MQTT over Websocket

[paho-mqtt](https://www.eclipse.org/paho/clients/python/docs/) can use WebSocket transport. Again I'm unsure how to integrate this with FastAPI. Could I use the `[user]` decorator. Probably not because that would just be the transport layer, not the protocol layer!

```python
[user].websocket("/sent_data")  #  PUT called by external client to send data here
async def recieved_data_mqtt_over_ws():
    pass
```

#### Would it be possible to ...?

Eventually something like this might be possible?

```python
[user].mqtt("/sent_data")  #  PUT called by external client to send data here
async def recieved_data_mqtt_over_ws():
    pass
```

I have not yet started to write code for this part of the project yet, but it’s on the horizon and thought I would try and get some advice sooner rather than later.
