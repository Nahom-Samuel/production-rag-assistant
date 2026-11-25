---
doc_id: fastapi-issue-657
source_uri: "https://github.com/fastapi/fastapi/issues/657"
source_group_id: public-issue-657
title: "Use UploadFile in Pydantic model"
---
# Ticket #657: Use UploadFile in Pydantic model

- **Labels:** question, question-migrate
- **Created:** 2019-10-25T20:50:26Z
- **Status:** closed

## User Report

**Description**

Is it possible to use `UploadFile` in a Pydantic model? The FastAPI docs [say](https://fastapi.tiangolo.com/tutorial/request-files/) “FastAPI's UploadFile inherits directly from Starlette's UploadFile, but adds some necessary parts to make it compatible with Pydantic and the other parts of FastAPI.” 

```python3
from fastapi import FastAPI, File, UploadFile
from pydantic import BaseModel

class PydanticFile(BaseModel):
    file: UploadFile = File(...)

app = FastAPI()

[user].post("/uploadfile/")
async def create_upload_file(file: PydanticFile):
    return {"filename": file.filename}
```

However, `UploadFile` does not seem to be compatible with Pydantic. The code above – derived from the example in FastAPI's [Request Files tutorial](https://fastapi.tiangolo.com/tutorial/request-files/) – raises a value error:

```
ValueError: Value not declarable with JSON Schema, field: file type=UploadFile required
```

## Resolution / Discussion

### Response 1

I'm a FastAPI/Starlette noob so take what I'm saying with a grain of salt, but I don't think what you are trying to do really makes sense.

When you are specifying a UploadFile I believe you are telling FastAPI/Starlette that you will be providing data in a multipart form body.  Pydantic is for describing the expected JSON format body.  So trying to combine the two doesn't really make sense because you need to do one or the other.

I could be off base though ... you can wait for someone else to chime in.

### Response 2

Thanks a lot for your helpful comment. So I guess I'd have to explicitly separate the file from the [JSON part of the multipart form body](url), as in:

```python3
class Properties(BaseModel):
    language: str = None
    author: str = None

[user].post("/uploadfile/")
async def create_upload_file(file: UploadFile = File(...),
                             properties: Properties):
    return {"filename": file.filename}
```

This seems to be working, and maybe query parameters would ultimately make more sense here.

### Response 3

When it says "adds necessary parts to make it compatible with Pydantic", it doesn't mean with pydantic BaseModel instances. FastAPI makes deep use of a lot of pydantic internals during the request-handling process, and I believe the modifications to the type are to make it compatible with that. In particular, it is used in a way that doesn't require it to be able to live as a field on a `BaseModel`.

Generally, you should only use `BaseModel` instances in FastAPI when you know you want to parse the model contents from the json body of the request.

If you want to make use of `UploadFile` as an attribute of a dependency class you can, it just can't be a pydantic model. (You can look at how the auth dependencies are implemented for an example along those lines.) A plain-old 3.7 dataclass would probably work for this.

### Response 4

> This seems to be working, and maybe query parameters would ultimately make more sense here.

I would go the more RESTful approach and use /author/{author name or id}/language/{language name or id}/file.  Upload is kind of implied with the POST request.  With that said, this discussion is no long Fast API based so we should probably discontinue that discussion here.

Good day and good luck ...
