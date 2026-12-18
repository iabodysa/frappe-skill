---
name: lucide-icons
description: frappe-ui 1.1.0 draws an icon from a lucide-<name> class as a CSS mask; an unknown lucide name and a class built at runtime both emit no CSS and render blank with no warning, and a bare feather name renders nothing since FeatherIcon left in 1.0.0.
triggers: ["matchComponents", "lucideIconsPlugin", "iconPackPlugin", "lucide-static", "lucide-", "lucideIcons", "isLucideIconString", "warnUnsupportedIconString", "Icon", "IconProps", "FeatherIcon", "feather-icons", "icon", "iconLeft", "iconRight", "name", "frappe-ui icon component", "the icon is just a blank space", "my icon does not show up and there is no error anywhere", "why is nothing rendered where the icon should be", "is not a supported icon string", "icon works in dev and is blank in the build", "the icon is the wrong colour", "how do i size an icon", "the icon falls back to a circle"]
product: frappe-ui
verified_version: "1.1.0"
---

# Icons

## paths

tailwind/lucideIconsPlugin.js — ICONS_DIR, normalizeStrokeWidth
tailwind/iconPackPlugin.js — iconPackPlugin, encodeSvgAsDataUri, readAvailableIconNames, matchComponents
src/utils/iconString.ts — isLucideIconString, isEmojiIconString, warnUnsupportedIconString
src/components/Icon/Icon.vue — resolvedIcon
src/components/Icon/types.ts — IconProps
vite/index.js — lucideIcons

## rules

MUST pass an icon prop a `lucide-<name>` string, an emoji string, or a Vue component; those are the three forms the library renders.
MUST expect any other string, such as a bare feather name like `home`, to render nothing; `FeatherIcon` was removed in 1.0.0.
MUST expect the warning for such a string to fire in development only, once per component and prop pair, and never in a production build.
MUST expect a `lucide-<name>` whose SVG is absent from the `lucide-static` icons folder to emit an empty rule, so the icon is blank and no warning fires, because the string still passes the `lucide-` check.
MUST write the full `lucide-<name>` class literally in source; a class assembled at runtime from a prefix and a variable is never seen by the Tailwind scanner and emits no CSS.
MUST size an icon with `size-*` and tint it with `text-*`; the class draws a block-level 1em square whose background is `currentColor` masked by the SVG.
MUST expect every lucide stroke width to be rewritten to 1.5 and no default colour to be set, so an icon inherits its parent's text colour.
MUST expect the icon rules to sit in the components layer, so a utility class on the same element wins without `!important`.
MUST expect `Icon` to prefer `icon` over `name` when both props are given.
MUST pass `lucideIcons: true` to `frappeuiPlugin` only when the app imports `~icons/lucide/*` or writes `<LucideX />` tags; the resolver is off by default because the library itself uses the class form.
MUST expect frappe-ui 0.1.105, which hrms/frontend and hrms/roster ship, to render icons through `FeatherIcon` from the `feather-icons` package, where an invalid name logs the valid list and renders a `circle`.

## how

At 1.1.0 an icon is a class, not a component lookup. The Tailwind plugin reads every SVG name from `lucide-static` once and registers `lucide-<name>`; the class only produces CSS when the scanner sees it written out whole in a source file the `content` globs cover. That is why a blank icon has three causes and none of them logs anything in production: a name lucide does not ship, a class built from a variable, or a file outside `content`.

The one case that does warn is the old habit carried over from 0.1.105 — a bare feather name. It renders nothing, and only a development build says so.
