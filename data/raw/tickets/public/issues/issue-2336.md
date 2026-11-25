---
doc_id: fastapi-issue-2336
source_uri: "https://github.com/fastapi/fastapi/issues/2336"
source_group_id: public-issue-2336
title: "Can't read settings .env file"
---
# Ticket #2336: Can't read settings .env file

- **Labels:** question, question-migrate
- **Created:** 2020-11-10T16:43:28Z
- **Status:** closed

## User Report

Not working for me...


    db_url="postgres" # .env file
   
    class Settings(BaseSettings):
       db_url: str

       class Config:
          env_file = ".env"


     settings = Settings()

  
     [user]_cache()
     def get_settings():
       return {
        "db_url": settings.db_url,
     }

Getting error -> **pydantic.error_wrappers.ValidationError: 1 validation error for Settings db_url field required (type=value_error.missing)**

## Resolution / Discussion

### Response 1

Do you have `python-dotenv` installed in your current working environment?

Also, try writing `db_url` without quotes, see examples from [`python-dotenv`'s documentation](https://pypi.org/project/python-dotenv/)

### Response 2

[user] Yes I have...I just follow the example here [docs](https://fastapi.tiangolo.com/advanced/settings/#reading-a-env-file)

### Response 3

Just to be sure ... , this script does not run in your setup?

```python
from pydantic import BaseSettings 
from functools import lru_cache
import dotenv


with open(".env", "wt") as fh:
    print("db_url=postgres", file=fh)


class Settings(BaseSettings):
   db_url: str

   class Config:
      env_file = ".env"


settings = Settings()

[user]_cache()
def get_settings():
   return {
    "db_url": settings.db_url,
 }

assert get_settings() == {'db_url': 'postgres'}
```

### Response 4

I'm having the same issue.
Here is my file structure
```

├── api
│   ├── config.py
│   ├── core
│   ├── crud.py
│   ├── database.py
│   ├── __init__.py
│   ├── main.py
│   ├── models.py
│   ├── schemas.py
│   ├── tests.py
│   └── utils.py
├── api_db.db
├──-.env
```

Here is my `api/config.py` file.
```
from pydantic import BaseModel

class Settings(BaseModel):
    app_name: str
    debug: bool = True

    cors_allowed_origins = ['*']

    smtp_ssl_port: int = 465
    admin_email: str
    admin_email_pass: str

    sqlalchemy_database_url: str = 'sqlite:///./api_db.db'

    class Config:
        env_prefix = ''
        env_file = '.env' 

settings = Settings()
```

Here is the end of the traceback.
```

  File "pydantic/main.py", line 362, in pydantic.main.BaseModel.__init__
pydantic.error_wrappers.ValidationError: 3 validation errors for Settings
app_name
  field required (type=value_error.missing)
admin_email
  field required (type=value_error.missing)
admin_email_pass
  field required (type=value_error.missing)

```

To me it seems this Config class isn't picking up the .env file.
I have all dependencies installed and followed the FastAPI docs, and the pydantic docs too.
