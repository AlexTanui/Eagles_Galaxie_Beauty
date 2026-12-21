# Deployment

## Website and API (Vercel)

The website (`apps/web`) and the API (`apps/api`) are deployed together as one
Vercel project, configured in [`vercel.json`](../vercel.json) using Vercel
Services (currently in beta):

- `/api/*` goes to FastAPI. The `/api` prefix is removed, so `/api/health`
  reaches `/health`.
- Everything else goes to Next.js.
- The site calls the API at `/api` on its own domain, so no API URL or CORS
  settings are needed.

### Deploy

From the repo root:

```bash
vercel link --yes --project eagle-galaxies      # first time only
vercel env add ANTHROPIC_API_KEY production     # paste the key when asked
vercel deploy --prod
```

The production link (for example `https://eagle-galaxies.vercel.app`) is
public. Preview links from `vercel deploy` sit behind Vercel login by default,
so share the production link with clients.

Without `ANTHROPIC_API_KEY`, the app still works: summaries come from built-in
templates and the chat assistant is turned off. With the key, every analysis
and chat message is billed to that Anthropic account. Set a monthly spend limit
in the Claude Console before sharing the link widely.

### Check it locally first

```bash
vercel dev --local --listen 3100   # runs both services; open http://localhost:3100
```

### Limits of the demo setup

- **Results storage:** results are kept in SQLite under `/tmp`, which only
  exists on one server instance. If Vercel starts a second instance, or
  restarts one, the assistant chat can lose a result (the user then sees
  "result not found" and retakes). This is fine for client demos. For real
  users, move the store (`app/utils/store.py`) to a hosted database such as
  Postgres (Neon) or Redis (Upstash) from the Vercel Marketplace.
- **Photo size:** Vercel limits request bodies to 4.5 MB. The web app
  shrinks photos to at most 1600 px on the long side before upload
  (`shrinkForUpload` in `apps/web/lib/api.ts`), which keeps them well under
  that limit.
- **Cold starts:** the first request after a quiet period loads OpenCV and the
  shade tables, which takes a few seconds.

## iOS app (Capacitor)

`apps/mobile` is a native iOS shell built with Capacitor. It opens the deployed
website (set in `capacitor.config.json` → `server.url`) in a full-screen view,
with camera and photo-library permissions declared in `Info.plist`. Website
updates reach the app immediately; the app only needs rebuilding when
`apps/mobile` changes.

### What you need

- **Xcode:** install it from the Mac App Store. Command Line Tools alone are
  not enough. Then run
  `sudo xcode-select -s /Applications/Xcode.app/Contents/Developer`.
- **An Apple ID:** enough to run the app on your own iPhone.
- **The Apple Developer Program ($99/year):** needed for TestFlight, which
  lets clients install the app, and for the App Store.

### Build and run

```bash
cd apps/mobile
npm install
npx cap sync ios       # after any change to capacitor.config.json or www/
npx cap open ios       # opens Xcode
```

In Xcode:

1. Select the **App** target, go to **Signing & Capabilities**, and choose your
   team.
2. If the bundle id `com.eaglegalaxies.shadematch` is already taken, change it.
3. Plug in your iPhone, pick it as the run destination, and press Run.

### Share with clients (TestFlight)

1. In Xcode, choose **Product → Archive**, then **Distribute App → App Store
   Connect**.
2. In App Store Connect, open the app, go to **TestFlight**, add testers by
   email (or create a public link), and submit for beta review. External
   testers need a short review, usually about a day.

### Before an App Store release

Apple rejects apps that are "just a website in a wrapper" (guideline 4.2).
TestFlight is fine for demos. For the App Store, add some native value first.
Options: the native camera with a face-framing guide, saved results on the
device, or a native share sheet. You will also need an app icon and splash
screen (`npx @capacitor/assets generate`), screenshots and a privacy policy
URL.
