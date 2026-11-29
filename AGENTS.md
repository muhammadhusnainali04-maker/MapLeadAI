# MapLead AI — Shared Project Rules

MapLead AI is a business lead-generation web app (React + FastAPI + SQLite).
These rules apply to every AI coding assistant working in this repo.
For architecture, conventions and workflow details, use the skill at
`.claude/skills/maplead-development/SKILL.md` (same content in `.github/skills/maplead-development/SKILL.md`).

## Rules
1. Inspect existing code before changing anything. Follow the existing architecture.
2. Do not delete working functionality without a clear reason. Do not rewrite the app for a small feature.
3. Never hardcode passwords or API keys. Secrets live in backend `.env` files only and are never sent to React.
4. Never invent business records or show sample data as real leads.
5. Compliance: no unauthorized Google Maps scraping, no bypassing CAPTCHAs or access controls, respect provider terms and rate limits.
6. Keep data providers behind the `BusinessDataProvider` abstraction.
7. AI-generated content must be clearly distinguishable from verified business data.
7a. Every API route except health and auth must require sign-in and be scoped to the current user.
8. Add tests for important functionality, run them after changes, and fix errors before saying a task is done. Do not claim something works without testing it.
9. Work milestone by milestone. Do not start the next milestone without the owner's approval.
10. Explain important changes in simple English.
