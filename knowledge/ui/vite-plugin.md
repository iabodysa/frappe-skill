---
name: vite-plugin
description: The installed frappe-ui ships one Vite helper, a dev-server proxy to the bench backend, not the multi-plugin frappeuiPlugin suite a newer release adds.
triggers: ["frappeuiPlugin", "proxyOptions", "frappeProxy", "frappe-ui vite config", "frappe-ui vite plugin", "there is no frappeuiPlugin in this version", "my vite config only has a proxy helper", "the dev server keeps forwarding requests to a backend i did not configure", "how do i proxy the bench backend from vite"]
product: frappe-ui
verified_version: "0.1.105"
---

# The Vite plugin

## paths

./vite.js — proxyOptions

## rules

MUST read `frappeuiPlugin`, `lucideIcons`, `jinjaBootData`, `buildConfig`, `siteBanner` and `frappeTypes` as names from a newer frappe-ui release; none of the `vite/` sub-plugins exist in the installed package, which ships only `vite.js` at its root.
MUST call the single export, `proxyOptions({ port, source })`, from the application's own `vite.config.js`; it returns `{ name, config }` with a dev-server `server.proxy` entry built from `source` and the bench's `common_site_config.json` webserver port.
MUST expect `port` to default to `8080` and `source` to default to the route regex `^/(app|login|api|assets|files|private)`, and MUST expect a missing `common_site_config.json` to fall back to port `8000` with a console message, not a thrown error.
NEVER expect this helper to inject Jinja boot data, to add a site banner, to generate HTML, or to decide a build output directory; it does none of that at this version — those are build-time and HTML concerns the application's own Vite config and template must still carry.

## how

This installed frappe-ui predates the plugin suite that a newer release ships under `vite/`. What it gives instead is one function, `proxyOptions`, that builds the dev-server proxy to the Frappe backend from the bench's own site config and a route regex. Everything else that a newer `frappeuiPlugin` call would opt an application into — the Jinja boot data injection, the generated HTML, the output-directory rewrite, the lucide icon resolver — is simply not present here, so an application on this version configures those itself.
