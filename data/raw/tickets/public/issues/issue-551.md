---
doc_id: fastapi-issue-551
source_uri: "https://github.com/fastapi/fastapi/issues/551"
source_group_id: public-issue-551
title: "Production configuration of gunicorn"
---
# Ticket #551: Production configuration of gunicorn

- **Labels:** question, question-migrate
- **Created:** 2019-09-19T15:48:30Z
- **Status:** closed

## User Report

NOTE: I'm not sure whether i should be filing this here or upstream on starlette. Please let me know if Starlette developers are more knowledgeable about this. However, I'm using fastapi.

What is a good configuration setting for gunicorn in production.

On reading documentation of gunicorn with uvicorn, there are lines like this 

> "Gunicorn provides a different set of configuration options to Uvicorn, so some options such as --limit-concurrency are not yet supported when running with Gunicorn"

Is it possible for you to share a list of options that work well ? One of the biggest question is around threads - should we set the threads option?
what about stuff like "worker_connections" , "keepalive" (especially in context of async code)
