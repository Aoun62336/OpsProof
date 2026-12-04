# Operator console

This React and TypeScript application shows workload observations, experiments,
incidents, investigations, runbooks, and independently recorded trial outcomes.
The authenticated control API supplies both the data and the capabilities
available in the selected environment.

## Develop against a local API

From this directory, use Node.js 24 and the committed npm lockfile:

```bash
npm ci
npm run dev
npm run lint
npm run test
npm run build
```

Vite listens on `127.0.0.1:5173` and proxies `/api` to a running control API
at `127.0.0.1:8090`. An isolated frontend preview needs that API for login and
live data. For the deployed local stack, see
[local Kubernetes setup](../../docs/operations/local-platform.md#open-the-operator-console).

Production Nginx serves compiled assets and proxies to the private control
Service. Browser requests use a same-origin HttpOnly session cookie.
Protected browser mutations carry a CSRF token. Keep secrets in server-side
configuration. The production build emits dependency and font notices at
`dist/third-party-licenses.txt`, served at `/third-party-licenses.txt`.

## UI conventions

Use the API's environment label in shared navigation and status displays.
The shared labels are **AWS EKS** and **Local**. Kubernetes pages can use
**Local Kubernetes** when describing the observed cluster. Use resource names
and command literals where operators need to identify or approve a specific target.

[CSS tokens](src/styles/tokens.css) own the Forest & Porcelain palette, typography,
and state colors. Use the existing OP mark, Instrument Sans for interface text,
Newsreader for selected headings, and IBM Plex Mono for identifiers. State
labels carry meaning independently of color. Keep keyboard focus visible,
support reduced motion, and verify access to navigation and sign-out in both
desktop and mobile layouts.

Render capability labels and disabled actions from the backend. Treat missing
and stale observations explicitly. Capacity requests and limits describe
configuration. Usage and cloud billing need their own evidence.

## Verify changes

Vitest covers UI behavior and formatting. The
[disposable SQL and browser harness](../../docs/operations/reliability-verification.md#real-sql-and-isolated-browser-validation)
checks the frontend with a live isolated API and database, including Playwright
and axe checks at five widths. Use the
[deployment evidence](../../docs/public/README.md#local-results-and-screenshots)
for prior captures.
