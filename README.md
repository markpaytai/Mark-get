# Mark-Gets POS

Back office for **Mark-Gets** — "Tell me what you want, Mark gets it for you" (personal shopping in Thailand + shipping abroad).
Built from the Znook POS system, with its own Firebase project, data and logins.

- `src/index.src.html` is the app (same page as the Claude artifact version).
  `python3 tools/port.py` turns it into `public/index.html` for Firebase (Firestore + Firebase Auth).
- Push to `main` and GitHub Actions deploys to `https://<project-id>.web.app`
  (hosting + Firestore rules + first logins). It needs the repo secret `FIREBASE_SERVICE_ACCOUNT`.
- First login: **MG001 / 1111** (owner). Change the PIN right after signing in: Settings → Staff → your name.
- Order numbers start with MGB, customer codes with MGC, staff IDs with MG.
- Firestore rules: only signed-in, active staff can read or write; staff list, settings and
  the terms picture are owner-only to change. If the deploy warns "Firestore rules not deployed",
  paste `firestore.rules` into Firebase console → Firestore → Rules once.
