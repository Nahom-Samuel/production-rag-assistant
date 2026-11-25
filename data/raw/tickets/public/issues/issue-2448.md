---
doc_id: fastapi-issue-2448
source_uri: "https://github.com/fastapi/fastapi/issues/2448"
source_group_id: public-issue-2448
title: "File Upload Difficulties"
---
# Ticket #2448: File Upload Difficulties

- **Labels:** question, question-migrate
- **Created:** 2020-11-30T20:00:45Z
- **Status:** closed

## User Report

Hello - I am not having any luck with file upload to FastAPI - I am trying to load JPEG images.  I have reviewed the other github, stackoverflow comments and none of the solutions work. 

I believe the issue is with the front-end - and I am able to get it to work with the swagger \docs interface.  From my front-end I have tried submitting directly from a form as well as formData via XMLHttpRequest and fetch (would prefer either of the latter).  I am using plain javascript. 

I am sure I am doing something wrong - I just don't know what it is.  Any advice would be deeply appreciated - I am 20+hours deep into trying to solve this one.  **Thanks in advance!**

**Here is the swagger curl:**
``curl -X POST "http://localhost:8000/staff/upload_image/" -H  "accept: application/json" -H  "Content-Type: multipart/form-data" -F "image=@_WGL1281.jpg;type=image/jpeg"
``

**Server Reply:  POST http://localhost:8000/staff/upload_image/ 422 (Unprocessable Entity)**

**Installed Versions:**
```
fastapi - 0.54.1
starlette - 0.13.2
pydantic - 1.5.1
python - 3.832
python-multipart - 0.0.5

```
**Server side code snippets:**

```
from fastapi import APIRouter, Request, Depends, File, UploadFile

[user].post("/staff/upload_image/")
async def upload_image(image: UploadFile = File(...)):
	print(image.filename)
	return {"filename": image.filename}

```

**client side:**
```
async function imageupload(){
            let imageinput = document.getElementById('testimage');
            let formData = new FormData();
            formData.append('imagefile', imageinput.files[0]);

            let response = await fetch('/staff/upload_image/', {
                method: 'POST',
                body: formData
            })

            await console.log(response);

```
