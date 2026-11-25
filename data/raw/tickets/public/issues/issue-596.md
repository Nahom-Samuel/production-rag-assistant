---
doc_id: fastapi-issue-596
source_uri: "https://github.com/fastapi/fastapi/issues/596"
source_group_id: public-issue-596
title: "Gunicorn Workers Hangs And Consumes Memory Forever"
---
# Ticket #596: Gunicorn Workers Hangs And Consumes Memory Forever

- **Labels:** question, reviewed, question-migrate
- **Created:** 2019-10-07T12:00:14Z
- **Status:** closed

## User Report

**Describe the bug**
I have deployed FastAPI which queries the database and returns the results. I made sure closing the DB connection and all. I'm running gunicorn with this line ;
`gunicorn -w 8 -k uvicorn.workers.UvicornH11Worker -b [ip] app:app --timeout 10`
So after exposing it to the web, I run a load test which makes 30-40 requests in parallel to the fastapi. And the problem starts here. I'm watching the 'HTOP' in the mean time and I see that RAM usage is always growing, seems like no task is killed after completing it's job. Then I checked the Task numbers, same goes for it too, seems like gunicorn workers do not get killed. After some time RAM usage gets at it's maximum, and starts to throw errors. So I killed the gunicorn app but the thing is processes spawned by main gunicorn proces did not get killed and still using all the memory. 

**Environment:**
 - OS:  Ubuntu 18.04
 - FastAPI Version : 0.38.1

- Python version : 3.7.4

## Resolution / Discussion

### Response 1

You're using the PyPy compliant uvicorn worker class - is your system based on PyPy? If you're running on cpython then I suggest you try out the cpython implementation `uvicorn.workers.UvicornWorker`.  

But in other news, I'm seeing something similar. I just run uvicorn with this:
`uvicorn --host [ip] --port 7001 app:api --reload` but in some cases the memory is never freed up.

For example this function:
```
[user].post("/randompath")
def get_xoxo(file: UploadFile = File(...)):
    k = []
    for i in range(10):
        k.append('gab' * 9999999)
```
When I hit the endpoint once, the memory is cleared up, but when I hit it 10x, some of the memory is left allocated and when I hit it another 10x, even more memory is left allocated. This continues until I run out of memory or restart the process.
If I change the `get_xoxo` function to be `async`, then the memory is always cleared up, but the function also blocks much more (which makes sense since I'm not taking advantage of any `await`s in there).

So - is there a memory leak? I'm not sure, but something is handled incorrectly.

My system is running on `python:3.7` Docker container. Basically the same problem occurs in production where uvicorn is run with `uvicorn --host [ip] --port %(ENV_UVICORN_PORT)s --workers %(ENV_UVICORN_WORKERS)s --timeout-keep-alive %(ENV_UVICORN_KEEPELIVE)s --log-level %(ENV_UVICORN_LOGLEVEL)s app:api`.

### Response 2

[user] 

This is probably an issue with starlette's `run_in_threadpool`, or maybe even the python ThreadPoolExecutor. If you port that endpoint to starlette, I expect you'll get the same behavior.

Recently the starlette and uvicorn teams have been pretty good about addressing issues; if you can reproduce the memory leak in starlette, I'd recommend creating an issue demonstrating it in the starlette (and possible uvicorn?) repos.

### Response 3

> You're using the PyPy compliant uvicorn worker class - is your system based on PyPy? If you're running on cpython then I suggest you try out the cpython implementation `uvicorn.workers.UvicornWorker`.

 I have noticed that too, under high load memory is left allocated but for single requests memory gets cleared up. And I already tried it making async but it is not deallocating the memory as well.



> [user]
> 
> This is probably an issue with starlette's `run_in_threadpool`, or maybe even the python ThreadPoolExecutor. If you port that endpoint to starlette, I expect you'll get the same behavior.
> 
> Recently the starlette and uvicorn teams have been pretty good about addressing issues; if you can reproduce the memory leak in starlette, I'd recommend creating an issue demonstrating it in the starlette (and possible uvicorn?) repos.

Hmm, reproducing it in Starlette makes sense. I will reproduce the issue and open an issue on Starlette repo. Thanks for the idea

### Response 4

[user] out of curiosity, why can't you use async with an await.sleep(0) thrown in there?
