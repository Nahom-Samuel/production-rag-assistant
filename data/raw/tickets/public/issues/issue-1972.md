---
doc_id: fastapi-issue-1972
source_uri: "https://github.com/fastapi/fastapi/issues/1972"
source_group_id: public-issue-1972
title: "French translations"
---
# Ticket #1972: French translations

- **Labels:** feature, lang-all, lang-fr
- **Created:** 2020-08-26T06:57:53Z
- **Status:** closed

## User Report

# Bonjour 🇫🇷

Welcome to the issue that coordinates the French translation effort.

## Purpose 

- Avoiding several people working on the same document at the same time. 

The first person who declares that he/she is working on a translation gets the responsibility to carry it out. If a PR seems to be stalled, we can discuss a transfer of responsibility here.

- Enforcing best practices

Best practices are listed later in this description. You can propose your practice at any time, ideally with a supporting source and an example. 

Defining and sharing best practices will help to avoid common mistakes and will allow faster and easier reviews.

- Help and build the community

Do not hesitate to ask any questions regarding the french translation effort here. The stronger the community, the more effective we will be and the more we will enjoy. 

- Provide a french translation for this awesome library (last but not least)

If you are here, you probably like **FastAPI**, and maybe you even speak French. Giving more people the opportunity to get started using the documentation in its native language will encourage adoption. In that spirit, let's contribute to the magic of open source in this way.

## How to contribute

### Review 

Keep in mind that the easiest way to participate is to review the PRs. We need to avoid accumulating PRs waiting for review.

### Translate

If you are not familiar with contributing to open source projects have a look at [redacted-github-url]

In any case, take a look at the documentation section related to the [contribution](https://fastapi.tiangolo.com/contributing/#development-contributing) and more precisely the part about the [documentation](https://fastapi.tiangolo.com/contributing/#docs).

Once you are decided to translate a document, make yourself known here by leaving a message here (eg. [redacted-github-url]/issues/1972#issuecomment-702956335).

### Organize

If you wish, your energy is welcome to help with the organization. Bringing together motivated people and helping them get the job done is essential. Moreover, we can surely learn a lot from the translation work of other languages that are much more advanced and we can have a significant impact if we put good processes in place that can help the whole community 

## Good practices

- technical terms 

Technical terms do not need to be translated. It is also a question of common sense, in certain conditions English can be preferred because the French version is not in use.
See: [redacted-github-url]/issues/1972#issuecomment-715500921

- punctuation and typography

For example, missing whitespace before/after punctuation. You can rely on [this page](https://leconjugueur.lefigaro.fr/ukponctuationtypographie.php) to help you.
see: [redacted-github-url]/pull/1973#issuecomment-1186304199

- structure the PR by commit

Splitting the commit will ease the review and helps to track the change on the original documentation while the PR is open.
(see: [example]([redacted-github-url]/pull/2234/commits)).

The first commit should only contain the copy of the English version of the document to the french one. With the exact same content (eg. 30f1dd6966ceedd9e8bea2d7aac7bbded9bbc568).

The second one is dedicated the index update (eg. 8ff5f7a6d4510819f95d570ac6a1d3279e2595ed)

And starting from this point you can start the translation. Notice that, thanks to this structure we can directly compare the two languages (eg. 3729f5b1c2bc858b15266aa4eae21bce07eb04c0).

Also, if the English document got updated, we just have to update the first commit and the conflicts will reveal updated part of the document 🪄 

## Recommended tools

- https://www.deepl.com
- https://www.linguee.fr
- https://www.wordreference.com
- https://french.stackexchange.com

## Resolution / Discussion

### Response 1

I'm starting with the `docs/index.md`: [redacted-github-url]/pull/1973

### Response 2

Hello, I would like to help with this but it is the first time I contribute to an open-source project. Could you summarize me the workflow to correctly push the update ?

### Response 3

[user] 
- Post here the page you'll be translating.
- Work on it.
- Create the PR with your work.
- Developers will review.
- Fix issues/get approvals.
- Wait for enough approvals (usually 2-3 are enough based on what I've seen).
- [user] will merge if everything is fine.

### Response 4

Thanks, So I am translating the features.md `docs/features.md` page
