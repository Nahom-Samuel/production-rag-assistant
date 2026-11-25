---
doc_id: fastapi-issue-3967
source_uri: "https://github.com/fastapi/fastapi/issues/3967"
source_group_id: public-issue-3967
title: "Error loading ASGI app. Could not import module \"src.main\""
---
# Ticket #3967: Error loading ASGI app. Could not import module "src.main"

- **Labels:** question, question-migrate
- **Created:** 2021-09-30T21:37:32Z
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
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.security.oauth2 import OAuth2PasswordRequestForm
from . import models
from . import services
from .database import engine, get_db
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

app = FastAPI()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl='login')

pwd_context = CryptContext(schemes=['bcrypt'], depracated='auto')

models.Base.metadata.create_all(bind=engine)

SECRET_KEY = '[SECRET KEY]'
ALGORITHM = 'HS256'
ACCESS_TOKEN_EXPIRE_MINUTES = 30



[user].get("/")
async def root():
    return {"message": "Hello World"}
    
[user].get("/test/")
async def test(token:str = Depends(oauth2_scheme)):
    return {'token', token}

[user].post('/login/{method}')
async def login(method: str, form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db), ):
    user = services.authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = services.create_access_token(
        data={"username": user.username, "email": user.email}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}
```


### Description

I saw the solution is changing 'main' -> 'src.main' so I tried that, but the same problem is occuring Even if I use 'cd src' to move to src and run 'uvicorn main:app --reload', errors continue. What do I need?

### Operating System

Linux

### Operating System Details

WSL 2

### FastAPI Version

0.68.1

### Python Version

3.8.10

### Additional Context

_No response_
