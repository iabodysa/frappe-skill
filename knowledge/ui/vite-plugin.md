---
name: vite-plugin
description: frappe-ui 1.1.0 frappeuiPlugin() returns an array of Vite plugins, most on by default and the lucide resolver off; its proxy derives the dev port from the bench webserver port, and it pre-bundles vue-sonner and reka-ui so a late dependency reload cannot swallow a toast or dialog.
triggers: ["frappeuiPlugin", "frappe-ui/vite", "frappeProxy", "FRAPPE_WEB_SERVER_PORT", "webserver_port", "frontendRoute", "__FRONTEND_ROUTE__", "jinjaBootData", "buildConfig", "siteBanner", "frappeTypes", "barrelImports", "codeLanguages", "benchFiles", "lucideIcons", "optimizeDeps", "proxyOptions", "frappe-ui vite config", "frappe-ui vite plugin", "the dev server keeps forwarding requests to a backend i did not configure", "how do i proxy the bench backend from vite", "vite dev server on the wrong port", "optimized dependencies changed reloading", "the first toast after starting the dev server never shows", "the desk route is not proxied"]
product: frappe-ui
verified_version: "1.1.0"
---

# The Vite plugin

## paths

vite/index.js — frappeuiPlugin, lucideIcons, barrelImports, codeLanguages, benchFiles, frappeProxy, jinjaBootData, buildConfig, siteBanner, frappeTypes, optimizeDeps, frontendRoute
vite/frappeProxy.js — frappeProxy, webserver_port

## rules

MUST import the default export of `frappe-ui/vite` and spread the array it returns into the Vite `plugins` list; `frappeuiPlugin(options)` returns several plugins, not one.
MUST expect `benchFiles` always, and `codeLanguages`, `barrelImports`, `frappeProxy`, `jinjaBootData` and `buildConfig` unless their option is `false`.
MUST expect `frappeTypes` only when its option is given, `siteBanner` only when it builds a plugin, and `lucideIcons` only when its option is truthy.
MUST pass `frontendRoute` when the app is served under a route; the plugin hands it to `buildConfig` and `siteBanner` and defines `__FRONTEND_ROUTE__`.
MUST expect the proxy's default `source` to be `^/(desk|app|login|api|assets|files|private)`, so `/desk` is forwarded to the bench.
MUST expect the backend port to come from `FRAPPE_WEB_SERVER_PORT`, then the bench's common site config `webserver_port`, then 8000.
MUST expect the dev-server port, when `port` is not passed, to be 8080 plus the backend port's offset from 8000, so a bench on 8001 serves Vite on 8081.
MUST expect the plugin to add `highlight.js/lib/core`, `reka-ui`, `vue-sonner` and `dompurify` to `optimizeDeps.include`, because a dependency Vite discovers late forces a full reload that wipes the module state behind `toast()` and `dialog`, and the toast or dialog just triggered never paints.
MUST expect frappe-ui 0.1.105, which hrms/frontend and hrms/roster ship, to ship only `proxyOptions({ port, source })` from `vite.js` at the package root, with port 8080 fixed and no `desk` in its route regex.

## values

always: benchFiles, frappeui-optimize-deps
default on: codeLanguages, barrelImports, frappeProxy, jinjaBootData, buildConfig
conditional: siteBanner, frappeTypes (option given), lucideIcons (option truthy), frappeui-define-frontend-route (frontendRoute given)
proxy source: `^/(desk|app|login|api|assets|files|private)`
port rule: vite port = 8080 + (webserver_port - 8000)

## how

The 1.1.0 entry is a suite, and most of it switches on by passing nothing: an option left out means the plugin runs. Turn one off with `false`; `frappeProxy`, `buildConfig` and `barrelImports` also take an options object.

The port rule matters on a bench that is not on 8000: the Vite port moves with it, and a bookmark to 8080 then reaches nothing.
