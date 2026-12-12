# Worklog

## Session 2026-12-11 (continued)

### Deploy to the user's Tidbyt (user: "you do everything")

- Wrote `deploy/tidbyt.env` (gitignored, chmod 600) with the device ID and API key the user supplied.
- The first `pixlet push` segfaulted in glibc `getaddrinfo` (pixlet's static binary on Arch). `push_to_tidbyt.sh` now sets `GODEBUG=netdns=go`. After that, the push succeeded to device `worryingly-true-swell-muskrat-791`, and `pixlet list` shows the `deltarune` installation.
- Git: commit `5ed9019` (animation fixes + deploy tooling) and commit `f0c544d` (DNS fix), both pushed to `origin/main` with the user's approval.
- `render services create` (cron job) failed with HTTP 402: the Render account needs a payment card. No Render service was created.
- I proposed GitHub Actions instead; that call was not approved, and no workflow or repo secrets were created.
- User asked for a deployed server instead of a cron job. Added `deploy/server.py`: a stdlib HTTP server that pushes every 5 min, serves `/`, `/latest.webp` and `/healthz`, and pings its own `RENDER_EXTERNAL_URL` to stay awake on the free plan. `push_to_tidbyt.sh` now honours `KEEP_WEBP`. The Dockerfile now runs the server. Tested locally: a real push succeeded and all endpoints responded.
- Commits `8fc6198` (server) and `2f9e973` (untrack an accidentally committed `deploy/__pycache__`) pushed to `origin/main`.
- Created Render web service `tidbyt-deltarune` (`srv-dce9r3tbedkc73ep9mbg`, free plan, Docker, health check `/healthz`) at https://tidbyt-deltarune.onrender.com, with the Tidbyt credentials and app options as env vars.

**Open items:** On the free plan the keep-alive self-ping is required; the service stops pushing if Render suspends it. The API key was pasted in chat; rotate it in the Tidbyt app if that is a concern, and update the env var on the Render service afterwards.

## Session 2026-12-11

### Fix animation issues found in Pixlet simulation; set up deploy to physical Tidbyt

**Request:** Review the latest (uncommitted) changes, run the app in the Pixlet simulator, fix animation issues, and get the app running on the user's Tidbyt.

**How it was checked:** `pixlet check` passed. Every mode was rendered with `pixlet render --gif` (with and without `show_clock` and `calendar_in_spotlights`), and frame contact sheets plus per-frame character bounding boxes were inspected. No frame-to-frame jitter was found in any scene. `scripts/build_all_scenes.py` was confirmed to reproduce all existing assets byte for byte before it was changed.

**Issues found and fixed:**
- Flowey scene was a 15-frame GIF at 20 s per frame (5 minutes) played with `show_full_animation`, which would monopolise the device rotation. It is now one still per quote (`scenes/flowey_quotes/quote_NN.png`), embedded as `FLOWEY_QUOTES_B64`. The app picks one quote per render, changing every minute.
- Lancer dance lost its held last beat: Pillow merges identical consecutive GIF frames (130+260 ms), but Pixlet ignores per-frame durations. Added `dedupe_hold_frames()` so the scene keeps all 6 frames.
- Clock overlay drew underneath the "LOCK IN TWIN" box in `lancer_bike` and over the character's head in the spotlights. Now the clock:
  - replaces the calendar's month header when a calendar is shown (`lancer_bike`, or spotlights with `calendar_in_spotlights`);
  - replaces the stats line ("LV 1", "PRINCE", ...) in the spotlights (`SPOTLIGHT_STATS_LINE`);
  - stays top-left in party and high-five;
  - is not drawn over Flowey's dialogue box.
- High-five sprites touched the bottom LED row. Added a 1 px bottom margin like the other scenes.
- The build script never re-embedded `RALSEI_SCENE_B64` or `LANCER_SCENE_B64`; it now does.

**Files modified:** `deltarune.star`, `scripts/build_all_scenes.py`, `.gitignore` (ignores `deploy/tidbyt.env`), regenerated `scenes/highfive_scene.gif`, `scenes/lancer_dance_scene.gif`.
**Files created:** `scenes/flowey_quotes/quote_00..14.png`, `deploy/push_to_tidbyt.sh`, `deploy/tidbyt.env.example`, `deploy/tidbyt-deltarune.service`, `deploy/tidbyt-deltarune.timer`, `Dockerfile`, `.dockerignore`, `docs/WORKLOG.md`.
**Git operations:** none yet.
**State changes outside the repo:** none.

**Open items / next steps:**
- User to put the Tidbyt Device ID and API key into `deploy/tidbyt.env`, then do a test push.
- After approval: commit, push to GitHub, and create the Render Cron Job (`*/5 * * * *`, Docker) with the Tidbyt secrets as env vars.
- The systemd timer units were written but not installed; the user chose Render instead.
