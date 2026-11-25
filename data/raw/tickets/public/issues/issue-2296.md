---
doc_id: fastapi-issue-2296
source_uri: "https://github.com/fastapi/fastapi/issues/2296"
source_group_id: public-issue-2296
title: "Typehints  instead of response_model"
---
# Ticket #2296: Typehints  instead of response_model

- **Labels:** feature, answered, reviewed
- **Created:** 2020-11-04T17:28:48Z
- **Status:** closed

## User Report

### First check

* [x] I added a very descriptive title to this issue.
* [x] I used the GitHub search to find a similar issue and didn't find it.
* [x] I searched the FastAPI documentation, with the integrated search.
* [x] I already searched in Google "How to X in FastAPI" and didn't find any information.
* [x] I already read and followed all the tutorial in the docs and didn't find an answer.
* [x] I already checked if it is not related to FastAPI but to [Pydantic]([redacted-github-url]).
* [x] I already checked if it is not related to FastAPI but to [Swagger UI]([redacted-github-url]).
* [x] I already checked if it is not related to FastAPI but to [ReDoc]([redacted-github-url]).
* [x] After submitting this, I commit to:
    * Read open issues with questions until I find 2 issues where I can help someone and add a comment to help there.
    * Or, I already hit the "watch" button in this repository to receive notifications and I commit to help at least 2 people that ask questions in the future.
    * Implement a Pull Request for a confirmed bug.

<!-- 

I'm asking all this because answering questions and solving problems in GitHub issues consumes a lot of time. I end up not being able to add new features, fix bugs, review Pull Requests, etc. as fast as I wish because I have to spend too much time handling issues.

All that, on top of all the incredible help provided by a bunch of community members that give a lot of their time to come here and help others.

That's a lot of work they are doing, but if more FastAPI users came to help others like them just a little bit more, it would be much less effort for them (and you and me 😅).

-->

### Example
Now:
```Python
from fastapi import FastAPI
from typing import Dict, List
app = FastAPI()


[user].get("/", response_model=Dict[str, List[str]])
def read_root():
    return {"Hello": ["tom", "hesus"]}
```
### The solution you would like
I want to do it through typehints:
```Python
from fastapi import FastAPI
from typing import Dict, List
app = FastAPI()


[user].get("/")
def read_root() -> Dict[str, List[str]]:
    return {"Hello": ["tom", "hesus"]}
```

## Resolution / Discussion

### Response 1

**I don't know** if it was only a decision or if there's an issue on the suggested approach.

My input here will be related to MyPy:

```python
from typing import Dict, List

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Potato(BaseModel):
    name: str
    color: str

[user].get("/")
def get_potato() -> Potato:
    return {"name": "best potato", "color": "purple"}
```

Doing as above, MyPy will get sad:
```bash
test.py:14: error: Incompatible return value type (got "Dict[str, str]", expected "Potato")
Found 1 error in 1 file (checked 1 source file)
```

Maybe a "FastAPI MyPy plugin" can be created to allow it (in case the suggestion is accepted and if is possible to create a plugin like that, I've never tried).

### Response 2

No, i want use annotations instead of response_model. i want fastapi to understand typehints

### Response 3

I understand what you said... I want that too. :eyes:

### Response 4

i think to do something like this:
```python
from typing import get_type_hints

[user].get("/")
async def root() -> dict:
    return {"hello": "world"}

hints = get_type_hints(root)
if "return" in hints:
    response_model  = hints["return"]

# or
# response_model = hints.get("return")
```
