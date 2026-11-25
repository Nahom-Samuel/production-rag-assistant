---
doc_id: fastapi-issue-1663
source_uri: "https://github.com/fastapi/fastapi/issues/1663"
source_group_id: public-issue-1663
title: "CORSMiddleware not work"
---
# Ticket #1663: CORSMiddleware not work

- **Labels:** question, answered, question-migrate
- **Created:** 2020-07-01T03:56:53Z
- **Status:** closed

## User Report

Hi,
I searched the FastAPI documentation( https://fastapi.tiangolo.com/tutorial/cors/). But get errors:
Access to XMLHttpRequest at "http://[ip]:8086/api" from origin "http://www.example.com" has been blocked by CORS policy:Response to preflight request doesn't pass access control check:No 'Access-Control-Allow-Origin' header is present on the requeste resource.

"http://[ip]:8086/api" and "http://www.example.com" are in same pc.

from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],      
    allow_credentials=True,
    allow_methods=["*"], 
    allow_headers=["*"],
)

## Resolution / Discussion

### Response 1

How do you make the request? Could you use the web devtools to see how the request look like (with HTTP headers)?

Also you may want to follow the issue template.

### Response 2

> How do you make the request? Could you use the web devtools to see how the request look like (with HTTP headers)?
> 
> Also you may want to follow the issue template.

var apiUrl = "http://[ip]:8086/api"; 
var data-from = {  };
$.ajax({
        url: apiUrl,
        type: 'POST',
        data: JSON.stringify(data-from),
        contentType: 'application/json;charset=utf-8',
        dataType: 'json',                 
        cache: false,
        crossDomain: true,
        async: true,
       success: function (data) {
               alert(JSON.stringify(data));                       
       },
       error: function (data, err) {
             alert("fail " + JSON.stringify(data) + " " + JSON.stringify(err));
       }
});

Client:
Accept: */*
Accept-Encoding: gzip, deflate
Accept-Language: zh-CN,zh;q=0.9
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/83.0.4103.97 Safari/537.36
Access-Control-Request-Headers: content-type
Access-Control-Request-Method: POST

Response:
HTTP/1.1 502 Fiddler

### Response 3

You should add `CORSMiddleware` like this:

```python
app.add_middleware(
CORSMiddleware,
allow_origins=["*"], # Allows all origins
allow_credentials=True,
allow_methods=["*"], # Allows all methods
allow_headers=["*"], # Allows all headers
)
```

### Response 4

Please note that Safari does not support the wildcard `*` in some fields.
If wildcard is used in the middleware config, the middleware should explicitly send all values being used.
Source:
https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Access-Control-Allow-Headers#Browser_compatibility
https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Access-Control-Allow-Methods#Browser_compatibility
