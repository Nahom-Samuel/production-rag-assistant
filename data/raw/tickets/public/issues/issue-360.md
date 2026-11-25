---
doc_id: fastapi-issue-360
source_uri: "https://github.com/fastapi/fastapi/issues/360"
source_group_id: public-issue-360
title: "enhance serialization speed"
---
# Ticket #360: enhance serialization speed

- **Labels:** question, question-migrate
- **Created:** 2019-07-02T07:19:27Z
- **Status:** closed

## User Report

**Description**

I have to return sometimes big objects, I'm constrained in the fact that chunking them is not an option

An example of such an object would be a dict `{"key:: value}` where value is a list of list, 20 list of 10k elements.

I wrote this simple [test case]([redacted-github-url]/blob/slow_serial/tests/test_serial_speed.py) that shows quite clearly the massive hit in several scenarios (run with `pytest tests/test_serial_speed.py --log-cli-level=INFO`) 
Here's the output:
```
======================================================================================================================= 1 passed in 3.68 seconds =======================================================================================================================
(fastapi) ➜  fastapi git:(slow_serial) ✗ pytest tests/test_serial_speed.py --log-cli-level=INFO
========================================================================================================================= test session starts ==========================================================================================================================
platform linux -- Python 3.6.8, pytest-5.0.0, py-1.8.0, pluggy-0.12.0
rootdir: /home/lotso/PycharmProjects/fastapi
plugins: cov-2.7.1
collected 1 item                                                                                                                                                                                                                                                       

tests/test_serial_speed.py::test_routes 
---------------------------------------------------------------------------------------------------------------------------- live log call -----------------------------------------------------------------------------------------------------------------------------
INFO     tests.test_serial_speed:test_serial_speed.py:39 route1: 0.05402565002441406
INFO     tests.test_serial_speed:test_serial_speed.py:18 app.tests.test_serial_speed.route1, 9.395180225372314, ['http_status:200', 'http_method:GET', 'time:wall']
INFO     tests.test_serial_speed:test_serial_speed.py:18 app.tests.test_serial_speed.route1, 9.395131000000001, ['http_status:200', 'http_method:GET', 'time:cpu']
INFO     tests.test_serial_speed:test_serial_speed.py:52 route1: 0.049863576889038086
INFO     tests.test_serial_speed:test_serial_speed.py:18 app.tests.test_serial_speed.route2, 10.358616590499878, ['http_status:200', 'http_method:GET', 'time:wall']
INFO     tests.test_serial_speed:test_serial_speed.py:18 app.tests.test_serial_speed.route2, 10.358592000000002, ['http_status:200', 'http_method:GET', 'time:cpu']
INFO     tests.test_serial_speed:test_serial_speed.py:64 route1: 0.05589580535888672
INFO     tests.test_serial_speed:test_serial_speed.py:18 app.tests.test_serial_speed.route3, 11.318845272064209, ['http_status:200', 'http_method:GET', 'time:wall']
INFO     tests.test_serial_speed:test_serial_speed.py:18 app.tests.test_serial_speed.route3, 11.318446000000002, ['http_status:200', 'http_method:GET', 'time:cpu']
PASSED                                                                                                                                                                                                                                                           [100%]

====================================================================================================================== 1 passed in 31.60 seconds =======================================================================================================================
```

all routes do the same with slight variations:

1. build a big object, it's a dict, one key and a list of list value with 3 sublists of 100k elements, a little bit extreme maybe but it's to show clearly the impact
2. return the object

as you can see the time taken to build such an object is small, around 0.05s, but...

route1 just returns it, it takes 9s
route2 returns it but has the `response_model=BigData` in the signature, it takes 1s more
route3 is not intuitive to me, I thought that by already building a BigData object and returning it, there would be no penalty, but it's again slower

How can I [...]?
improve performance


edit: the tests are available at this branch, can PR should you want to [redacted-github-url]/tree/slow_serial
