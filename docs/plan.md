# Stronghold Plan

## Goal

Build Stronghold, a mobile-friendly web app for logging gym climbing sessions. Start with top-rope climbing and a simple, reliable logging flow.

## Decisions

- **Stack:** Go and DynamoDB.
- **Budget:** Keep total operating costs under $5/month.
- **Hosting:** Run the Go server on AWS Lambda, using the Lambda Web Adapter so the same code runs locally and online. Put an API Gateway HTTP API in front of it to support a custom domain, which is set in `infra/cdk.context.json` and not committed. Don't also enable a Lambda function URL, because it would bypass the gateway. When login is added, turn off API Gateway's default address if a custom domain is set, so the app has only one address.
- **Deployment:** Define the AWS resources with CDK in Python, in the `infra/` folder.
- **Cost protection:** Before going online, set an AWS budget alert, API Gateway request limits, and a Lambda concurrency limit. The budget alert only warns; it doesn't stop spending.
- **Login:** People create their own account with a username and password, using one shared invite link. Nobody can sign up without it. The link can be replaced if it leaks, without affecting existing accounts.
- **Account security:** Store only a bcrypt hash of each password, limit repeated wrong guesses, and keep people signed in with a secure cookie.
- **Forgotten passwords:** No email is collected, so an admin runs a command that creates a one-time reset link.
- **Logging:** Provide a form and a chat box. Chat accepts a whole session or a single climb, extracts details into the form, and requires the user to review and confirm before saving.
- **Route matching:** The form and chat suggest matching existing routes before creating a new one, so climbs on the same route stay linked across sessions.
- **Chat scope:** Logging climbs only for the initial version.
- **Climbing types:** Support top rope first; shape the data model so other climbing types and strength training can be added later.

## Data to Track

**People**
- Username
- Password hash
- Date joined

**Routes**
- Gym
- Rope number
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
- Outcome: sent (clean), finished (reached the top with falls or rests), or not finished
- Send style (optional), when sent: onsight, flash, or redpoint
- Falls (optional): number of falls on the go being logged
- Notes

**Send styles**
- Onsight: clean on the first try ever, with no prior information.
- Flash: clean on the first try that session, even if the route was tried or sent in an earlier session.
- Redpoint: clean after an earlier try in the same session.

Flash and redpoint are defined per session here. In standard usage, a flash is only possible on the first try ever. Save the style the person gives, and leave it blank if they don't give one.

Attempts are not tracked separately. If someone restarts after an early fall, log one climb for the final go: a clean restart is a redpoint. Mention the restart in the notes if it matters.

The app can work out which routes someone tried across sessions from their logged climbs, so this needs no extra field. The definitions and data can be changed later based on user feedback.

Give each climb its own ID so the same person can log the same route more than once in a day.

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
3. Add invite-only sign-up and login.
4. Add manual climb logging.
5. Add chat-assisted session entry and review.
6. Have a test user try the app and use their feedback to choose next improvements.

## Open Choices

- Chat model and provider; Claude Haiku 5.5 on Amazon Bedrock is a candidate.

Before adopting any candidate, check that it fits the budget, implementation needs, and deployment plan.
