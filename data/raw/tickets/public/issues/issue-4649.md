---
doc_id: fastapi-issue-4649
source_uri: "https://github.com/fastapi/fastapi/issues/4649"
source_group_id: public-issue-4649
title: "No objects ever released by the GC, potential memory leak?"
---
# Ticket #4649: No objects ever released by the GC, potential memory leak?

- **Labels:** question, question-migrate
- **Created:** 2022-03-04T15:48:32Z
- **Status:** closed

## User Report

### First Check

- [X] I added a very descriptive title to this issue.
- [X] I used the GitHub search to find a similar issue and didn't find it.
- [X] I searched the FastAPI documentation, with the integrated search.
- [X] I already searched in Google "How to X in FastAPI" and didn't find any information.
- [X] I already read and followed all the tutorial in the docs and didn't find an answer.
- [X] I already checked if it is not related to FastAPI but to [Pydantic]([redacted-github-url]).
- [X] I already checked if it is not related to FastAPI but to [Swagger UI]([redacted-github-url]).
- [X] I already checked if it is not related to FastAPI but to [ReDoc]([redacted-github-url]).

### Commit to Help

- [X] I commit to help with one of those options 👆

### Example Code

```python
# From the official documentation
# Run with uvicorn main:app --reload
from fastapi import FastAPI

app = FastAPI()


[user].get("/")
async def root():
    return {"message": "Hello World"}
```


### Description

Use the minimal example provided in the documentation, call the API 1M times. You will see that the memory usage piles up and up but never goes down. The GC can't free any objects. It's very noticeable once you have a real use case like a file upload that DoS'es your service.


![memory-profile](https://user-images.githubusercontent.com/4538351/156794820-5bad7c00-6e02-4e27-bac3-ab488baa0df4.png)

Here some examples from a real service in k8s via lens metrics:

<img width="677" alt="Screenshot 2022-03-04 at 16 47 18" src="https://user-images.githubusercontent.com/4538351/156794991-abe94e21-57f4-4d96-a347-35a96e72c0d3.png">

<img width="681" alt="Screenshot 2022-03-03 at 20 19 22" src="https://user-images.githubusercontent.com/4538351/156795013-0a9792c3-8948-4d62-93af-31c41626f1eb.png">

### Operating System

Linux, macOS

### Operating System Details

_No response_

### FastAPI Version

0.74.1

### Python Version

Python 3.10.1

### Additional Context

_No response_

## Resolution / Discussion

### Response 1

Are you using `--reload` as part of your entrypoint like the comment at the top of the code block indicates? What limits if any are you running with in Kube? Those graphs don't look like leaks, they look like constant memory usage to me so my interpretation of what might be happening is that upon application instance initialization some objects are being loaded into memory and those are never being released for whatever reason, likely they're being used by the application itself. These could be connections of various sorts, some data that is getting served, hard to say without seeing the actual production service. Memory leaks usually look like a somewhat constant increase in memory usage until a threshold is breached and then the service is OOM'd.

### Response 2

What uvicorn version are you using?

Do you have a health check that sends an TCP ping?

If answers above are: "not the latest" and "yes", then bump uvicorn to the latest one.

### Response 3

Is the application running in the docker container? In the container, python recognizes the memory and CPUs of the host, not the resources limited of the container, which may cause the GC not to be actually executed.

Similar problems have occurred in my application before. I solved them with reference to this issue: [redacted-github-url]/issues/596#issuecomment-635184641

### Response 4

I have solved this issue with following settings:

- python=3.8.9
- fastapi=0.63.0
- uvicorn=0.17.6
- uvloop=0.16.0
