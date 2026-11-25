---
doc_id: fastapi-issue-3273
source_uri: "https://github.com/fastapi/fastapi/issues/3273"
source_group_id: public-issue-3273
title: "Too many emojis in 'Concurrency and async / await' explanation"
---
# Ticket #3273: Too many emojis in 'Concurrency and async / await' explanation

- **Labels:** question, question-migrate
- **Created:** 2021-05-21T15:20:25Z
- **Status:** closed

## User Report

The explanation page for concurrency, and more specifically its example with burgers (https://fastapi.tiangolo.com/async/#concurrent-burgers) becomes hard to read for me because of its many emojis.

An excerpt:

> You go with your crush 😍 to get fast food 🍔, you stand in line while the cashier 💁 takes the orders from the people in front of you.
> Then it's your turn, you place your order of 2 very fancy burgers 🍔 for your crush 😍 and you.
> You pay 💸.
> The cashier 💁 says something to the guy in the kitchen 👨‍🍳 so he knows he has to prepare your burgers 🍔 (even though he is currently preparing the ones for the previous clients).
> The cashier 💁 gives you the number of your turn.
> While you are waiting, you go with your crush 😍 and pick a table, you sit and talk with your crush 😍 for a long time (as your burgers are very fancy and take some time to prepare ✨🍔✨).
> As you are sitting on the table with your crush 😍, while you wait for the burgers 🍔, you can spend that time admiring how awesome, cute and smart your crush is ✨😍✨.
...
But as you go away from the counter and sit on the table with a number for your turn, you can switch 🔀 your attention to your crush 😍, and "work" ⏯ 🤓 on that. Then you are again doing something very "productive" 🤓, as is flirting with your crush 😍.

In my opinion, the many emojis don't add anything to the explanation and make it hard to read. **Every emoji breaks the flow when reading because my eyes are distracted by the emojis' size and colour.**

Is the '😍' after every 'crush' necessary? Same with burger and 🍔, cashier and 💁 and so on.

I propose cutting down on or completely removing emojis from the documentation to help with readability.

The same issue, though less pronounced, is also apparent in the section 'Asynchronous Code' (https://fastapi.tiangolo.com/async/#asynchronous-code).

***

(If you want to know what it feels like to read the documentation, try reading this:)

In my 🧑opinion 🤔, the many🔢 emojis don't add anything😣 to the explanation😪 and make it hard to read😓. Every emoji🤪 breaks the flow☄🌬 when reading📖 because my eyes👀👀 are distracted😜😒 by the emojis' size🥵 and colour🤡.

## Resolution / Discussion

### Response 1

Emojis are part of our culture. :sweat_smile:

> (If you want to know what it feels like to read the documentation, try reading this:)

I've read the documentation, and I don't feel the same as reading your example, as it's clearly ill-intentioned to prove your point. :kissing: 

That being said, we can wait to see if people have the same opinion as you, and/or you can propose a PR changing that page, and [user] you'll check it at some point.

I don't think this change is needed, nor do I feel harmed by those emojis, sometimes I even get the opposite effect as the one you mentioned. Which I think is because humans tend to relate images better than letters. 

EDIT: Well... Months have passed, and my opinion has changed. I no longer have strong feelings about this. Although, I think the most important argument here is the one mentioned [here]([redacted-github-url]/issues/3273#issuecomment-1018297338). :wave:

### Response 2

you can write non emojis one in your self page.

### Response 3

That page was painful to read. Can the emojis be toned down please? 

For a middle ground, perhaps introduce them in the opening sentence, and then stick to using them at the end of sentences, avoiding the temptation to use them mid-sentences outside their first occurrence.

### Response 4

"we can wait to see if people have the same opinion as you". It's been a few months, which seems like a reasonable time frame for waiting and seeing. The original post has 14 thumbs up and 2 thumbs down, so it seems like the community is in favor of it.
