---
doc_id: fastapi-issue-4263
source_uri: "https://github.com/fastapi/fastapi/issues/4263"
source_group_id: public-issue-4263
title: "🙏 Find maintainers for FastAPI"
---
# Ticket #4263: 🙏 Find maintainers for FastAPI

- **Labels:** question, answered, reviewed, question-migrate
- **Created:** 2021-12-08T12:51:54Z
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


### Description

At the moment, all contributions to the FastAPI are made with [user] (directly or through a PR review).  

[user] is doing a great job 💪, but fast developing project with great community like FastAPI demand much more time.  
(It can be seen by the number of open issues and pull request)

### Wanted Solution

Suggestion is to __find several active community members__ and add them to the __repository maintainers__, as other projects (e.g. Flask and Django) do. 👨‍👩‍👧‍👦

This will help the development of the project and make the atmosphere for third-party contributors much more pleasant. 👾

Hope [user] will consider this possibility

upd: discussion on this #3970

### Wanted Code

```python
from fastapi.community import active_members  

active_members.make_maintainers()
```

## Resolution / Discussion

### Response 1

100% this. To stay at the level of Flask and Django, there needs to be a team of core maintainers. We can't just rely on a single person. 

FastAPI being a single maintainer project is a big reason some companies don't want to start experimenting with it/using it.

### Response 2

Totally! We have the same issue in our company  
FastAPI is Great and we use it for demo and inner projects, however, for production we have to use something else. 

I really want it become only-option for python api. And we'll have `1.0.0` soon with a great maintainers team.

### Response 3

[user] it's not clear if this is just something that you hope for, or if it's an initiative that you have [user]'s blessing to undertake. Can you clarify?

### Response 4

[user] No, it's an initiative. Sorry if I was vague.  

This is an `enhancement` issue, so it is call to the community in general and to [user] in particular to consider this way of developing of the FastAPI.
