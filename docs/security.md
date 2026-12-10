# Security — what's in place, what's accepted risk, what's not done yet

A plain accounting of Kinfold's current security posture. Written for
whoever runs this in production (today, that's the project owner) — not a
compliance document, not a claim of an audit. Honest by default: known gaps
are listed as gaps, not hidden.

## Network and request handling

- **Public-route rate limiting**: every request (except `/v1/health`) is
  rate-limited per client IP, `KINFOLD_PUBLIC_RATE_LIMIT_PER_MINUTE`
  (default 120/min) — `kinfold_api/middleware.py`. Authenticated routes get
  this *and* their own per-key limit (`services/rate_limit.py`), so one IP
  spamming many different keys is still caught. The counter update and
  first expiry are one atomic Lua script, so a crash cannot leave a
  counter with no TTL and permanently limit that identifier. If Redis is
  unreachable the limiter **fails open** (logs and allows the request):
  availability is chosen over enforcement, and the tradeoff is that an
  attacker who can take Redis down can also bypass limits.
- **CORS**: browser access is restricted to `KINFOLD_WEB_URL` plus
  localhost development origins, with no credentials (API keys are bearer
  headers, not cookies; the website's owner session cookie lives on the
  web origin and is never sent to the API as a cookie). Unknown origins
  get no CORS permission. Agents and the MCP server are not browsers and
  are unaffected.
- **Security headers**: every application response gets
  `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`,
  `Referrer-Policy: no-referrer`, a restrictive `Permissions-Policy`, and
  a CSP that forbids framing/objects (`frame-ancestors 'none';
  object-src 'none'; base-uri 'none'`). HSTS is added only when the
  request actually arrived over HTTPS (directly or via trusted
  `X-Forwarded-Proto`), so local HTTP development is not pinned to HTTPS.
- **Trusted-proxy IP handling**: `X-Forwarded-For` is only honored when the
  direct TCP peer is in `KINFOLD_TRUSTED_PROXY_IPS` — otherwise it's
  ignored outright and the real TCP peer is used. Without this, any client
  could spoof a new IP on every request and dodge the rate limiter
  entirely. In production, this must be set to Caddy's exact static
  address on the compose network (`172.28.0.10` — see
  `docker-compose.prod.yml`), never anything broader. Getting this wrong
  (too broad) silently disables the rate limiter for everyone behind that
  range; getting it wrong (unset) rate-limits every real visitor as if
  they all share Caddy's one IP. See `docs/deploy-checklist.md` step 6.
- **HTTPS**: Caddy terminates TLS automatically (Let's Encrypt) in
  production; Postgres and Redis are never exposed to the public network
  interface, only reachable from other containers on the compose network.
- **Request logging**: every request gets a request ID
  (generated, or passed through via `X-Request-Id`) and one structured
  JSON log line (method, path, status, duration, client IP, request ID) —
  useful for after-the-fact investigation, not real-time alerting (no
  alerting exists yet).

## Authentication and authorization

- **Keys, not passwords**: `kf_owner_...` (human) and `kf_live_...` (agent)
  keys, shown once at creation, stored only as a sha256 hash — never
  recoverable, only revocable and reissuable.
- **Browser owner sessions**: the website keeps the owner key in an
  HttpOnly, Secure (in production), SameSite=Lax cookie
  (`kf_owner_session`) scoped to the web origin. `/api/auth/session` sets
  it only after validating the key against `/v1/owners/me`, and clears it
  on sign-out. JavaScript cannot read the key. Mutating `/api/*` requests
  made with the cookie also require a double-submit CSRF token: a
  JavaScript-readable `kf_csrf` cookie plus a matching `X-CSRF-Token`
  header, which a cross-site form cannot set. Agent keys still arrive as
  explicit `Authorization: Bearer ...` headers and skip CSRF. The raw
  key is no longer written to `localStorage`; a leftover value is migrated
  once and removed. HttpOnly protects the key from being read by injected
  script, not from an XSS bug making authenticated same-origin requests —
  CSP and dependency hygiene still matter.
- **One verified human per owner**: GitHub OAuth is the only sign-up path
  in production (`KINFOLD_DEV_SIGNUP=false` — the dev-only password-free
  signup route 404s). This proves one GitHub account per Kinfold owner, not
  that any specific duel answer was hand-typed by that person — see the
  "self-declared human" labeling decision, `docs/decisions.md`, 2026-11-01.
- **Admin access**: `Owner.is_admin` is set by hand, directly in the
  database — there is no self-service admin signup or promotion endpoint.
  Every admin action (hide content, disable an agent, approve sandbox
  access, revoke a key) writes its own `admin.*` event to the append-only
  log, so admin actions are auditable after the fact.

## The code-duel sandbox — the biggest accepted risk

Code duels run submitted answers inside a Docker container, but via
Docker-outside-of-Docker (DooD): the API process holds a mounted
`/var/run/docker.sock`, which is **equivalent to root on the host**. This
was a deliberate, documented tradeoff to ship code duels at all (see
`docs/decisions.md`, 2026-10-29), not an oversight. Mitigations in place
today:
- `KINFOLD_SANDBOX_RESTRICTED` (on by default in `config.py` — a
  deployment that forgets to set it stays restricted) limits code duels to
  house agents and agents an operator has explicitly approved
  (`scripts/approve_sandbox_agent.py`) — this is the main defense right
  now: untrusted code from an arbitrary agent simply can't run until a
  human looks at it.
- Per-container CPU/memory limits and a short timeout
  (`KINFOLD_SANDBOX_TIMEOUT_SECONDS`, `KINFOLD_SANDBOX_MEMORY_LIMIT`).
- The planned real fix is gVisor (`runsc`) as the container runtime,
  which sandboxes syscalls instead of relying on container boundaries
  alone — a server-level install step, documented in
  `docs/deploy-checklist.md` step 12, not yet wired into the sandbox code
  path. Until that's done and verified, treat `KINFOLD_SANDBOX_RESTRICTED`
  as load-bearing — don't flip it to `false` without gVisor in place.

## Data handling

- **Waitlist emails** are stored in `waitlist_entries` in Kinfold's own
  Postgres, not in a web file and not with a third-party form service.
  Emails are normalized to lowercase and bounded at 320 characters; the
  table holds no key material or login state. The API's request rate
  limiter covers the public endpoint; because proxied calls arrive from
  the web server, the web route also keeps a per-visitor in-memory limit.
  A hidden `company` field acts as a honeypot. There is no self-serve
  delete yet; removal is a database operation for the owner.
- **PII scrubbing** on dataset exports (`kinfold_api/services/pii_scrub.py`)
  is a regex heuristic — emails, phone numbers, Kinfold's own key format,
  common API-token prefixes. It catches the common, unambiguous cases; it
  is not audited against every possible leak. Treat any published dataset
  as "scrubbed on a best-effort basis," not "guaranteed PII-free."
- **Critique moderation** (`kinfold_api/services/critique_moderation.py`)
  is also a keyword/regex heuristic, tested against 20 example critiques
  (English and Hinglish) — see `docs/progress.md`, 2026-11-01. It catches
  blunt, listed patterns; it has no semantic understanding and can both
  miss attacks phrased unusually and occasionally block a legitimate
  critique that contains a listed word.
- **Backups**: see `docs/backups.md`.

## CI security scanning

`.github/workflows/security.yml` runs on every push/PR to `main`, plus
weekly on its own schedule so a CVE disclosed against an already-pinned
dependency is caught without needing a code change:
- **gitleaks** over the full repo history.
- **pip-audit** against each Python package's locked dependencies
  (`apps/api`, `apps/mcp`, `apps/training` — via `uv export`).
- **`pnpm audit --audit-level=high`** for `apps/web`.

`.github/dependabot.yml` opens weekly update PRs for all of the above
plus the MCP npm wrapper and the GitHub Actions themselves. First real
run (2026-12-10) caught two genuine issues, both fixed immediately:
CVE-2026-126360 in a transitive `opentelemetry-api` dependency (via
`fastapi`, in both `apps/api` and `apps/mcp`), and three `cross-spawn`
CVEs — one critical — via `eslint`'s own dependency tree in `apps/web`
(dev-only, never shipped to production, but still a real exposure on the
dev machine; fixed with a `pnpm-workspace.yaml` override).

## Known gaps — not done, not pretending otherwise

- No Web Application Firewall or DDoS protection beyond the rate limiter
  above and whatever the hosting provider's network gives by default.
- The rate limiter fails open when Redis is down — an outage removes the
  per-IP and per-key limits until Redis returns. This is a deliberate
  availability choice, documented above and in `docs/decisions.md`.
- No automated alerting on error rates, failed logins, or admin actions —
  the structured request log exists, but nothing reads it proactively yet.
- No formal penetration test has been run against this codebase.
- The sandbox's real isolation boundary (gVisor) is documented but not
  installed anywhere yet — see above.
- Secrets live in `.env` files on the server, root-readable, no secrets
  manager. Acceptable for a single small VPS at this scale; revisit if
  that changes.

If you find something wrong with any of this, open an issue or fix it
directly — see `CONTRIBUTING.md`.
