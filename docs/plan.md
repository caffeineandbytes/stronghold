# Stronghold Plan

## Goal

Build Stronghold, a mobile-friendly web app for logging gym climbing sessions. Start with top-rope climbing and a simple, reliable logging flow.

## Decisions

- **Stack:** Go and DynamoDB.
- **Budget:** Keep total operating costs under $5/month.
- **Logging:** Provide a form and a chat box. Chat accepts a whole session or a single climb, extracts details into the form, and requires the user to review and confirm before saving.
- **Chat scope:** Logging climbs only for the initial version.
- **Climbing types:** Support top rope first; shape the data model so other climbing types and strength training can be added later.

## Data to Track

**Routes**
- Gym
- Name
- Color
- Grade
- Setter
- Set date
- Tags

**Climbs**
- Person
- Date
- Route
- Outcome: sent or not sent
- Send style, when sent: onsight, flash, redpoint, or other
- Notes

**Attempts**
- Attempt number
- Result: sent, fell, gave up, or other
- Notes

Keep attempts distinct so a climb’s outcome and send style can be recorded separately from what happened on each try.

## Example Session Input

- 10a, Name 1, purple, crimpy, flashed
- 10b, Name 2, red, slopers, sent
- 11a, Name 3, white, finished, fell twice
- 9, Name 4, blue, warm up, flashed
- 12d, Name 5, yellow, chimney, pushed, didn't finish

The chat flow should turn entries like these into reviewable form fields. When information is missing or ambiguous, show it for correction rather than silently guessing.

## Build Order

1. Show a hello page locally.
2. Put the page online.
3. Add login.
4. Add manual climb logging.
5. Add chat-assisted session entry and review.
6. Have a test user try the app and use their feedback to choose next improvements.

## Open Choices

- Hosting and deployment approach; AWS Lambda is a candidate.
- Chat model and provider; Claude Haiku 5.5 on Amazon Bedrock is a candidate.
- Sign-in provider; Google sign-in is a candidate.

Before adopting any candidate, check that it fits the budget, implementation needs, and deployment plan.
