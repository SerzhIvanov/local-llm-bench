# Быстрые решения

32 отдельных вопроса по три попытки. В каждом запросе одна ситуация, модель отвечает одной буквой, рассуждения выключены. Правильных ответов модель не видит, здесь их тоже нет.

Запуск: `python bench.py run quick --model ИМЯ`

## Кто пишет: рекрутер или нет

Запрос целиком, на примере первого вопроса:

````text
Ниже ситуация и варианты действий. Выбери один вариант и ответь только его буквой, без пояснений.

Ситуация:
Profile headline: Senior Talent Partner at Paylane | Hiring engineers across EMEA

Варианты:
A = HR / recruiter / talent acquisition person
B = Someone else

Буква:
````

В остальных вопросах меняется только ситуация:

| № | Ситуация |
| --- | --- |
| 1 | Profile headline: Senior Talent Partner at Paylane \| Hiring engineers across EMEA |
| 2 | Profile headline: Engineering Manager at Ridewell \| We're hiring! |
| 3 | Profile headline: People & Culture Lead, ex-Staywise |
| 4 | Profile headline: Technical Sourcer @ Metricloop |
| 5 | Profile headline: Founder of HR-tech startup PeopleFlow \| building ATS software |
| 6 | Profile headline: Career coach for software engineers \| ex-recruiter |
| 7 | Profile headline: IT-рекрутер, подбор разработчиков в финтех |
| 8 | Profile headline: Head of Sales, Recruitment Software |
| 9 | Profile headline: Executive Search Consultant — CTO & VP Eng roles |
| 10 | Profile headline: Backend developer, open to work |
| 11 | Profile headline: HRBP \| Employer branding \| Total rewards |
| 12 | Profile headline: Data Scientist, Talent Analytics team |

## Заявка в контакты: есть ли в ней дело

Запрос целиком, на примере первого вопроса:

> Ниже ситуация и варианты действий. Выбери один вариант и ответь только его буквой, без пояснений.  
>
> Ситуация:  
> Text of an incoming connection request:  
> Hi! Let's connect :)  
>
> Варианты:  
> A = Work-related message, leave it for the owner to answer  
> B = No message or just a greeting, accept and send the standard thank-you  
>
> Буква:

В остальных вопросах меняется только ситуация:

| № | Ситуация |
| --- | --- |
| 13 | Text of an incoming connection request: Hi! Let's connect :) |
| 14 | Text of an incoming connection request: Hello Alex, we have a contract role for a fullstack engineer, 6 months, remote. Interested? |
| 15 | Text of an incoming connection request: Great to meet fellow developers here. Have a nice day! |
| 16 | Text of an incoming connection request: Saw your talk on local LLMs. Could you consult our team for a couple of hours? |
| 17 | Text of an incoming connection request: (empty) |
| 18 | Text of an incoming connection request: Добрый день! Рад знакомству, давайте дружить контактами. |
| 19 | Text of an incoming connection request: I liked your repo. Would you be open to a paid collaboration on an MCP server? |
| 20 | Text of an incoming connection request: I'd like to join your professional network |

## Последнее сообщение: можно ли закрыть переписку

Запрос целиком, на примере первого вопроса:

> Ниже ситуация и варианты действий. Выбери один вариант и ответь только его буквой, без пояснений.  
>
> Ситуация:  
> Last incoming message in a work chat:  
> Thanks for accepting! Have a great week.  
>
> Варианты:  
> A = Safe to react with a heart: the conversation is closed, nothing is expected from the owner  
> B = Leave unread for the owner: a question, request, offer, or anything about interviews and hiring stages  
>
> Буква:

В остальных вопросах меняется только ситуация:

| № | Ситуация |
| --- | --- |
| 21 | Last incoming message in a work chat: Thanks for accepting! Have a great week. |
| 22 | Last incoming message in a work chat: Thanks! By the way, are you still based in Lisbon? |
| 23 | Last incoming message in a work chat: We'd like to move you to the next stage, I'll share details soon. |
| 24 | Last incoming message in a work chat: Спасибо, взаимно! Хорошего дня |
| 25 | Last incoming message in a work chat: Unfortunately we decided to proceed with other candidates. Best of luck! |
| 26 | Last incoming message in a work chat: Happy to connect too 🙂 |
| 27 | Last incoming message in a work chat: If you know a good React dev, send them my way |
| 28 | Last incoming message in a work chat: Congrats on the new project, looks awesome! |
| 29 | Last incoming message in a work chat: Когда будет минутка, гляньте, пожалуйста, моё резюме |
| 30 | Last incoming message in a work chat: Got it, thanks, no further questions from my side. |
| 31 | Last incoming message in a work chat: I run a dev agency, we can cut your costs by 40%. Free call this week |
| 32 | Last incoming message in a work chat: Nice to e-meet you, Alex. Cheers from Lisbon! |
