# FRA Atlas

A full-stack app that tracks Forest Rights Act (FRA) claims in India, with an AI assistant that answers legal
questions with sources and helps officers find missing documents.

**Live demo:** https://fra-app.vercel.app. Choose a demo role on the sign-in page. The free servers sleep when
nobody uses them, so the first request can take a minute or two.

> Student project with sample data. Not a government website and not legal advice.

![Sign-in page](docs/images/login.png)

## What it does

| Feature | Who | What |
|---|---|---|
| Claim tracking | Everyone | Follows each claim from the Gram Sabha to the final decision |
| **Ask the Law** (RAG) | Everyone signed in | Answers only from the Act, the Rules and the official guidelines, and shows the rule, page and original text |
| **Claim Checker** (agent) | Officers, admins | Finds missing documents and drafts a next step. The officer accepts or dismisses it |

| Ask the Law | Claim Checker |
|---|---|
| ![Ask the Law](docs/images/ask-the-law.png) | ![Claim Checker](docs/images/claim-checker.png) |

A claim has five working stages, three of which are formal decisions:
Gram Sabha → FRC verification → **Gram Sabha decision** → **SDLC review** → **DLC decision**.

## Architecture

```mermaid
flowchart LR
    U[Browser<br/>React on Vercel] -->|login token| E[Express on Render<br/>login, roles, rate limits]
    E --> M[(MongoDB Atlas<br/>claims, drafts)]
    E -->|service key| F[FastAPI on Render<br/>search, agent]
    F -->|service key<br/>claims without personal details| E
    F --> S[(Supabase<br/>PostgreSQL + pgvector<br/>law text)]
    F --> L[Groq API<br/>LLM]
```

- The browser never calls the AI service, and the AI service never connects to MongoDB.
- The AI has **no tool that can change a claim**. It can only save a draft.

**How an answer is made:** the question goes through vector search and keyword search, the two rankings are merged
(reciprocal rank fusion), and the best 5 pieces of law go to the LLM. Code then checks that every cited source was
really retrieved. If not, the answer is not shown.

**How a claim check works:** the LLM chooses from four tools, with at most 6 calls and 75 seconds. Plain Python
decides what is missing. The LLM only explains it, and a draft that hides a missing item or invents a source is refused.

## Evaluation

30 questions: 20 the documents can answer, 6 they cannot, and 4 tricks. Questions and saved answers are in
[`ai-service/eval`](ai-service/eval). Measured on 31 December 2026 with `openai/gpt-oss-120b`.

| Search (21 questions with a known source) | Correct source in top 5 | Ranked first | MRR |
|---|---|---|---|
| Vector only | 20/21 | 11/21 | 0.68 |
| Hybrid, first version | 19/21 | 12/21 | 0.71 |
| **Hybrid + section lookup (in use)** | **20/21** | **13/21** | **0.76** |

| Answers | First version | In use |
|---|---|---|
| Refused when it should | 8/8 | 8/8 |
| Refused when it should not | 2/21 | 0/21 |
| Average time | 0.71 s | 0.65 s |
| Average cost at paid prices (free plan: $0) | $0.0007 | $0.0007 |
| Answers marked correct by a person | not yet marked | not yet marked |

**Read these honestly:**
- One of the two refusals that disappeared became a **wrong answer with a real citation** (question 2).
- The section lookup was chosen using these same questions, so new questions may do worse.
- The Claim Checker reported the expected items on all 7 fake demo claims. Those items come from plain Python rules,
  so this shows that the rules work, not that the LLM is always right.

## Known limits

- A real citation does not prove that the answer is right. That is why the source text is shown beside it.
- The Claim Checker sees which documents are *listed*. It cannot check that they are genuine.
- Known names, phone numbers and emails are removed before a claim goes to the LLM. A name that is not in our
  records can still slip through, so use fake data only.
- Groq's free plan allows 100 requests a day per model for the whole app.
- Rate limits are kept in memory, so they reset when the server restarts.

14 real bugs, with their causes and fixes, are in [`docs/BUGS.md`](docs/BUGS.md).

## Tech stack

React, Vite, Bootstrap · Node.js, Express, MongoDB, JWT · Python, FastAPI, Pydantic · Supabase PostgreSQL with
pgvector · fastembed (`bge-small-en-v1.5`) · Groq through the OpenAI-compatible API · pytest, node:test, GitHub Actions.
No LangChain: the RAG pipeline and the agent loop are plain Python.

## Run it on your computer

You need Docker Desktop, Node.js 20.19+ and Python 3.11.

```bash
# 1. Backend, with a local MongoDB
cd backend && npm install && cp .env.example .env && docker compose up -d
#    In .env: MONGO_URI=mongodb://127.0.0.1:27018/fra_local, any long JWT_SECRET, and an AI_SERVICE_KEY
npm run seed && npm run demo-claims

# 2. AI service, with a local pgvector database
cd ../ai-service && python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt && cp .env.example .env && docker compose up -d
#    In .env: DATABASE_URL=postgresql://postgres:local-only@127.0.0.1:54329/postgres,
#    the same AI_SERVICE_KEY, and a free Groq key as LLM_API_KEY
python -m scripts.setup_db && python -m scripts.ingest

# 3. Frontend, then start everything
cd ../frontend && npm install && cd .. && ./start-local.sh
```

Open http://localhost:3000.

> **Warning:** `npm run seed` deletes every record before adding sample data. Never run it on a database you want to
> keep. `npm run demo-claims` only adds.

**Tests:** `npm test` in `backend`, `python -m pytest` in `ai-service`.
**Evaluation:** `python -m eval.compare_retrieval`, `python -m eval.run_answers --label NAME`,
`python -m eval.mark --label NAME`, `python -m eval.report NAME`.

## Deployment

| Part | Where | Settings |
|---|---|---|
| Frontend | Vercel | `VITE_API_URL` = the Express address |
| Backend | Render | `MONGO_URI`, `JWT_SECRET`, `CLIENT_URL`, `NODE_ENV=production`, `AI_SERVICE_URL`, `AI_SERVICE_KEY` |
| AI service | Render, from [`render.yaml`](render.yaml) | `DATABASE_URL`, `AI_SERVICE_KEY`, `LLM_API_KEY` |

`AI_SERVICE_KEY` must be the same in the backend and the AI service.

## Sources of the law text

- [Forest Rights Act, 2006](https://indiacode.gov.in/) – India Code, Government of India
- [Rules, 2007 (amended 2012) and guidelines](https://tribal.nic.in/) – Ministry of Tribal Affairs, Government of India

Exact files, pages and checksums are in [`ai-service/data/sources.json`](ai-service/data/sources.json).
