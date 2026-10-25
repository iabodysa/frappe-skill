---
name: lucide-icons
description: The installed frappe-ui renders icons from the feather-icons package through one validated prop, not from a lucide Tailwind plugin and Vite resolver a newer release adds.
triggers: ["matchComponents", "lucideIcons", "FeatherIcon", "feather-icons", "validIcons", "icon", "iconLeft", "iconRight", "name", "there is no lucide plugin in this version", "frappe-ui icon component", "the icon is just a blank space", "my icon does not show up and there is no error anywhere", "why is nothing rendered where the icon should be", "console warns the icon name must be one of a list", "the icon falls back to a circle"]
product: frappe-ui
verified_version: "0.1.105"
---

# Icons

## paths

src/components/FeatherIcon.vue — name, validIcons, strokeWidth
src/components/Button/Button.vue — iconLeft, icon, iconRight

## rules

MUST read `lucideIconsPlugin`, the `lucide-<name>` Tailwind class, and the Vite icon resolver (`lucideIcons`, `generateIconModule`) as names from a newer frappe-ui release; neither a `tailwind/` nor a `vite/` directory exists in the installed package, and `FeatherIcon.vue` never branches on a `lucide-` prefix.
MUST pass `FeatherIcon`'s `name` prop a key from the `feather-icons` package's own icon set; the prop validator checks it against `Object.keys(feather.icons)`.
MUST expect an invalid `name` to log a collapsed console group naming every valid icon, and MUST expect the icon to render anyway, as the `circle` icon, because the render function falls back to it when the requested one is missing.
NEVER read a missing icon as a blank render on this version: it is a visible `circle`, accompanied by a console warning, not a silent empty element.
MUST expect `Button`'s `icon`, `iconLeft` and `iconRight` to accept a string icon name, a component, or a render function, and to pass a string straight to `FeatherIcon` with no prefix branching.
MUST expect the default stroke width to be `1.5`, set once as the prop's default, not rewritten by two separate paths.

## how

This installed frappe-ui predates the lucide integration a newer release adds. There is one icon component, `FeatherIcon`, backed by the `feather-icons` npm package, and one way to misuse it: pass a `name` the package does not ship. That case is not silent — the prop validator logs the full list of valid names to the console — and it is not blank either, because the render function substitutes the `circle` icon when the lookup fails. A reader chasing a blank icon on this version is looking for the wrong failure mode; check the console for the validator's warning first.
