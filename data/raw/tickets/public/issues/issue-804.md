---
doc_id: fastapi-issue-804
source_uri: "https://github.com/fastapi/fastapi/issues/804"
source_group_id: public-issue-804
title: "Are there any api developer docs?"
---
# Ticket #804: Are there any api developer docs?

- **Labels:** question, investigate, question-migrate
- **Created:** 2019-12-19T02:23:52Z
- **Status:** closed

## User Report

### First check

* [x] I used the GitHub search to find a similar issue and didn't find it.
* [x] I searched the FastAPI documentation, with the integrated search.
* [x] I already searched in Google "How to X in FastAPI" and didn't find any information.

### Description

What I mean by api developer docs are basically something like sphinx docs for function definitions. This is usually generated from function docstrings (which I didn't see any in my small amount of browsing the FastAPI codebase). For example, here are the docs for github3 https://github3py.readthedocs.io/en/master/api-reference/index.html. It is an easy way to click through the entire package and see class and function definitions.

Does FastAPI have these? The tutorial docs look pretty good, but sometimes I just want to know what all the function parameters are independent of the context in a tutorial.

## Resolution / Discussion

### Response 1

Not yet. I expect to use [redacted-github-url] at some point.

But first I have to clean up some of the parameters, define a docstring style, and add docstrings everywhere.

### Response 2

[user] 
Hi! Just out of interest, but what do you think about using [pawamoy/mkdocstrings]([redacted-github-url])? I recently used this project and it worked without any problems.

### Response 3

I have used https://www.sphinx-doc.org/en/master/ before and they look pretty nice. Works very well for Python code in my opinion.

### Response 4

[user] if you were able to define a docstring style I'd be happy to start contributing some notes.  I habitually check documentation in my IDE and would love to have some quick references available for FastAPI.

As far as picking a style, of course the mk tools want the docstrings to be in Markdown.  Unfortunately PyCharm won't render / extract any useful information from the docstrings unless they are in one of it's supported formats (e.g. reStructuredText, Epytext) none of which use Markdown to my knowledge.  Maybe that won't matter though because markdown is so easy to read unrendered.
