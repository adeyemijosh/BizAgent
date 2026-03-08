# 🤖 BizAgent — AI Business Intelligence Agent

> Turn your business data into plain English answers. No SQL. No dashboards. Just ask.

---

## What Is BizAgent?

BizAgent is an AI-powered business intelligence agent that connects to your existing data sources — Postgres, MySQL, Shopify, Stripe — and lets anyone in your business ask questions about their data in plain English and get instant, accurate answers.

Instead of hiring a data analyst, building a dashboard, or learning SQL, a business owner can just type:

> *"Why did revenue drop last Tuesday?"*
> *"Which products have the highest return rate this month?"*
> *"Who are my top 20 customers by lifetime value?"*

And get a clear, actionable answer in seconds — with the SQL that ran behind it, a chart recommendation, and a follow-up insight they probably didn't think to ask.

---

## The Problem It Solves

Most small and mid-size businesses are sitting on valuable data they can't access. Their options today are:

- Hire a data analyst ($80–120k/year)
- Buy a BI tool like Tableau or Looker (complex, expensive, requires training)
- Ask a developer to write queries (slow, creates a bottleneck)
- Export to Excel and do it manually (error-prone, time-consuming)

BizAgent removes all of that. It plugs into your existing data in minutes and gives every business owner the same insight capability as a fully staffed data team.

---

## What It Does

**Answers questions about your data in plain English**
Connect your database or SaaS tools once. Then ask anything. BizAgent translates your question into SQL, runs it safely against your data, and explains the results in clear language — not just numbers.

**Embeds directly into any website or dashboard**
Drop one `<script>` tag onto any page and a chat bubble appears. Your customers or team can ask questions without ever leaving your existing tools.

**Exposes a clean REST API**
Any application can call BizAgent via API. Send a question, get a structured JSON response with the answer, insight, chart data, and a follow-up suggestion.

**Sends proactive alerts**
Set natural language conditions like *"notify me when refunds exceed 5% of orders"* and BizAgent monitors your data every 15 minutes, firing alerts to email or Slack automatically.

**Maintains conversation context**
Ask a follow-up question and BizAgent remembers what you were just discussing. No need to repeat context.

---

## Who It Is For

| User | How they use it |
|---|---|
| **E-commerce founders** | Track revenue, returns, best sellers, ad ROI |
| **SaaS companies** | Monitor churn, MRR, feature adoption |
| **Restaurants & local businesses** | Understand margins, busy hours, top items |
| **Agencies** | Track client profitability and team utilisation |
| **Developers** | Embed it into any product as an AI data layer |

---

## How It Works
```
User types a question in plain English
         ↓
BizAgent reads your database schema
         ↓
Claude AI translates the question into SQL
         ↓
SQL runs safely (read-only) against your data
         ↓
Claude AI interprets the results
         ↓
User gets a clear answer + insight + chart suggestion
```

The whole round trip takes under a second for most questions.

---

## Tech Stack

| Layer | Technology |
|---|---|
| AI Brain | Anthropic Claude (claude-sonnet-4) |
| Backend API | Python, FastAPI |
| Database | PostgreSQL + SQLAlchemy |
| Caching & Rate Limiting | Redis |
| Supported Datasources | PostgreSQL, MySQL, Shopify, Stripe |
| Widget | Vanilla JavaScript (zero dependencies) |
| Infrastructure | Docker, Docker Compose, Nginx |

---