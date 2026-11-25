---
doc_id: fastapi-issue-1624
source_uri: "https://github.com/fastapi/fastapi/issues/1624"
source_group_id: public-issue-1624
title: "The memory usage piles up over the time and leads to OOM"
---
# Ticket #1624: The memory usage piles up over the time and leads to OOM

- **Labels:** question, investigate, question-migrate
- **Created:** 2020-06-25T14:56:21Z
- **Status:** closed

## User Report

### First check

* [x] I added a very descriptive title to this issue.
* [x] I used the GitHub search to find a similar issue and didn't find it.
* [x] I searched the FastAPI documentation, with the integrated search.
* [x] I already searched in Google "How to X in FastAPI" and didn't find any information.
* [x] I already read and followed all the tutorial in the docs and didn't find an answer.
* [ ] I already checked if it is not related to FastAPI but to [Pydantic]([redacted-github-url]).
* [ ] I already checked if it is not related to FastAPI but to [Swagger UI]([redacted-github-url]).
* [ ] I already checked if it is not related to FastAPI but to [ReDoc]([redacted-github-url]).
* [x] After submitting this, I commit to one of:
    * Read open issues with questions until I find 2 issues where I can help someone and add a comment to help there.
    * I already hit the "watch" button in this repository to receive notifications and I commit to help at least 2 people that ask questions in the future.
    * Implement a Pull Request for a confirmed bug.

<!-- 

I'm asking all this because answering questions and solving problems in GitHub issues consumes a lot of time. I end up not being able to add new features, fix bugs, review Pull Requests, etc. as fast as I wish because I have to spend too much time handling issues.

All that, on top of all the incredible help provided by a bunch of community members that give a lot of their time to come here and help others.

That's a lot of work they are doing, but if more FastAPI users came to help others like them just a little bit more, it would be much less effort for them (and you and me 😅).

-->

### Example

Here's a self-contained, [minimal, reproducible, example](https://stackoverflow.com/help/minimal-reproducible-example) with my use case:

<!-- Replace the code below with your own self-contained, minimal, reproducible, example, if I (or someone) can copy it, run it, and see it right away, there's a much higher chance I (or someone) will be able to help you -->

```Python
from fastapi import FastAPI

app = FastAPI()


[user].get("/")
def read_root():
    return {"Hello": "World"}
```

### Description

<!-- Replace the content below with your own problem, question, or error -->

* Open the browser and call the endpoint `/`.
* It returns a JSON with `{"Hello": "World"}`.
* But I expected it to return `{"Hello": "Sara"}`.

### Environment

* OS: [e.g. Linux / Windows / macOS]:
* FastAPI Version [e.g. 0.3.0]:

To know the FastAPI version use:

```bash
python -c "import fastapi; print(fastapi.__version__)"
```

* Python version:

To know the Python version use:

```bash
python --version
```

### Additional context

<!-- Add any other context or screenshots about the question here. -->
Tracemalloc gave insight on the lines , that are top consumers of memory: (top one seems to be below line in uvicorn)
/usr/local/lib/python3.6/site-packages/uvicorn/main.py:305:
Line:
loop.run_until_complete(self.serve(sockets=sockets))

## Resolution / Discussion

### Response 1

> same issue i faced [user]

Any solution to overcome that [user]

### Response 2

No [user], 
are you using aiohttp as http clients in your service ?
[redacted-github-url]/issues/1623

### Response 4

```python
[user].get("/")
def read_root():
  return {"Hello": "World"}
```
Surely the expected behaviour here is to return `{"Hello": "World"}`?

If you want this function to return `{"Hello": "Sara"}` you'd probably need to do something like:

```python
[user].get("/")
def read_root():
  return {"Hello": "Sara"}
```

Further, I can't reproduce your error on my "machine" (it's sitting on a cloud somewhere). You can [see the full details here](https://repl.it/repls/ImpoliteLightblueDemos) but everything looks to be working fine.

I suspect that this is specific to your operating system setup, etc. Would you please provide some more info needed/useful to know in context of how to reproduce the error?

 * How much RAM does your machine have?
 * How much memory is each function using (ideally include all the debugging output).
This wil look something like the below (example from the Python documentation)
```
[ Top 10 ]
<frozen importlib._bootstrap>:716: size=4855 KiB, count=39328, average=126 B
<frozen importlib._bootstrap>:284: size=521 KiB, count=3199, average=167 B
/usr/lib/python3.4/collections/__init__.py:368: size=244 KiB, count=2315, average=108 B
/usr/lib/python3.4/unittest/case.py:381: size=185 KiB, count=779, average=243 B
/usr/lib/python3.4/unittest/case.py:402: size=154 KiB, count=378, average=416 B
/usr/lib/python3.4/abc.py:133: size=88.7 KiB, count=347, average=262 B
<frozen importlib._bootstrap>:1446: size=70.4 KiB, count=911, average=79 B
<frozen importlib._bootstrap>:1454: size=52.0 KiB, count=25, average=2131 B
<string>:5: size=49.7 KiB, count=148, average=344 B
/usr/lib/python3.4/sysconfig.py:411: size=48.0 KiB, count=1, average=48.0 KiB
```
 * Does your out-of-memory error include a traceback? Please include that if that's the case.
