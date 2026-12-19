# InterviewMe

**Practise for the job you actually want.** Paste any job description, bring your own AI key, and get an interviewer that asks about exactly what that job needs, then shows you how you did.

**Live site:** https://interviewme-ai.vercel.app (early access: accounts open soon)

---

## How it works

1. **Add your AI key.** OpenAI, Anthropic (Claude), Groq, Google Gemini, OpenRouter, or any OpenAI-compatible endpoint. Your key is checked before it is saved and stored encrypted.
2. **Paste a job description.** Add your CV too if you like, so the questions fit your experience.
3. **Get an interview plan.** The skills to test come only from the job posting, each with a clear scoring guide and questions to ask.
4. **Practise.** The AI interviewer runs the interview and scores your answers against that guide.

You pay nothing to InterviewMe. The AI calls run on your own key, so you stay in control of cost and of which model you use.

## Status

| Part | State |
|---|---|
| Landing page | Live |
| Bring your own AI key | Done (backend) |
| Job description to interview plan | Done (backend), waiting for review |
| Live interview with your key | In progress |
| Scorecard after the interview | Planned |
| Sign in with GitHub | Done, waiting for review |
| Sign-up on the live site | Opens when the backend is hosted |

## Run it on your computer

You need [Docker](https://www.docker.com/) and [Git](https://git-scm.com/).

```bash
git clone https://github.com/ispastro/InterviewAI.git
cd InterviewAI
docker compose up -d
```

Then open:

- **App:** http://localhost:3000
- **API docs:** http://localhost:8000/docs (every endpoint, try them in the browser)

That starts the database, the API and the website. Nothing else to install.

<details>
<summary>Run without Docker</summary>

You need Python 3.12, Node.js 20 and Postgres 17.

```bash
# API
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # then fill in the values it describes
alembic upgrade head
uvicorn app.main:app --reload

# Website (in a second terminal)
cd frontend
npm install
npm run dev
```

</details>

## Run the tests

```bash
docker compose up -d postgres
cd backend
pip install -r requirements-dev.txt
python -m pytest
```

Some tests need the real Postgres database, because they check that each user only ever sees their own data. Set these two variables to run them:

```bash
export TEST_DATABASE_URL=postgresql+asyncpg://interviewme_app:interviewme_app_dev_password@localhost:5432/interviewme
export TEST_MIGRATION_DATABASE_URL=postgresql+asyncpg://interviewme:interviewme_dev_password@localhost:5432/interviewme
```

## What it's built with

- **Website:** Next.js, TypeScript, Tailwind CSS, hosted on Vercel
- **API:** Python, FastAPI, SQLAlchemy
- **Database:** Postgres, with row-level security so users' data stays separate
- **AI:** whichever provider you bring. One small layer talks to all of them, so nothing is tied to a single vendor

## Project layout

```
backend/    API, database models, migrations and tests
frontend/   The website
.github/    Automatic tests for every pull request
```

## Contributing

1. Branch from `dev` with a short name like `feat/what-it-does` or `fix/what-it-fixes`.
2. Write commit messages like `feat: add X` or `fix: stop Y` ([Conventional Commits](https://www.conventionalcommits.org/)).
3. Open a pull request into `dev`. The tests run automatically.
4. `dev` is released to `main`, and the website updates itself from `main`.

Questions or ideas? [Open an issue](https://github.com/ispastro/InterviewAI/issues).

## License

MIT
