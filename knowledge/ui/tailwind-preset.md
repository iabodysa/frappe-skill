---
name: tailwind-preset
description: The preset's theme plugin states colours, radius, shadow, font size and screens outside extend, so those scales replace Tailwind's — 2xl:, slate and the bare rounded emit no CSS — and the package's content globs never reach the app through the preset.
triggers: ["preset.js", "darkMode", "plugins", "theme", "borderRadius", "boxShadow", "fontSize", "screens", "extend", "safelist", "hoverOnlyWhenSupported", "content", "frappe-ui/tailwind", "addBase", "addComponents", "generateColorPalette", "buildFontSize", "buildRadiusConfig", "buildBoxShadowConfig", "lucideIconsPlugin", "frappe-ui tailwind preset overrides theme", "rounded class missing", "rounded-md does nothing", "my text size class does nothing and there is no error", "why does a class straight from the docs produce no styles here", "some colour names work and others are completely ignored", "the widest screen size prefix has no effect at all", "i added one font size to my config and every other size disappeared", "adding a custom size broke all the built in sizes", "how do i change a corner radius or a shadow across the whole app", "the buttons from the component library come in completely unstyled", "styles are missing only for the components that came from the package", "hover style never shows on the phone"]
product: frappe-ui
verified_version: "1.1.0"
---

# The Tailwind preset

## paths

tailwind/preset.js — darkMode, future, safelist, plugins, spacing
tailwind/plugin.js — buildFontSize, buildRadiusConfig, buildBoxShadowConfig, WEIGHT_VARIANTS, borderRadius, boxShadow, fontSize, screens, extend
tailwind/tokens.js — fontSize, screens, radius, shadows, spacing
tailwind/colorPalette.js — generateColorPalette, FAMILY_ORDER
tailwind/content.js — content
tailwind/index.js — content

## rules

MUST import the preset from `frappe-ui/tailwind`; at 1.1.0 the `tailwind/` folder sits at the package root, not under `src/`.
MUST expect `preset.js` to carry the dark-mode selector, `future.hoverOnlyWhenSupported`, `theme.extend.spacing`, a `prose`/`prose-v3` safelist and four plugins.
MUST expect every `hover:` utility to compile under a hover-capable, fine-pointer media query, so a hover style never paints on a touch-only phone.
MUST read the theme plugin as the file holding the design decisions, since its second argument states `colors`, `borderRadius`, `boxShadow`, `container`, `fontSize` and `screens` outside `extend`.
MUST expect a key the theme plugin states to replace Tailwind's scale for that key, while a key it leaves alone still comes from Tailwind.
MUST expect exactly 4 breakpoints, so a `2xl:` variant emits nothing.
MUST expect numeric radius keys only, with no `DEFAULT`, so the bare `rounded` and the named `rounded-md`, `rounded-lg`, `rounded-xl` emit nothing; write `rounded-4` for 8px.
MUST expect each radius and shadow utility to compile to a CSS variable, so a themed page retunes it at runtime without a rebuild.
MUST expect `theme.colors` to be the generated palette, so Tailwind's slate, zinc, indigo, sky, rose, lime, emerald, fuchsia, stone and neutral are absent.
MUST expect a weight to ship as a component class `text-<size>-<weight>` for `medium`, `semibold` and `bold`, with the bare `text-<size>` as regular.
MUST spread the `content` export of `frappe-ui/tailwind` into the application's own `content` array, because Tailwind v3 never merges `content` from a preset and every frappe-ui component class is a literal inside the package.
MUST write every size, radius, shadow or colour change into the application's own Tailwind config under `theme.extend`, never under `theme`, because a bare `theme.fontSize` there replaces every size key.
NEVER open a component file to change a size, a radius, a shadow or a breakpoint; the application's Tailwind config is the whole of it.
MUST expect frappe-ui 0.1.105, which hrms/frontend and hrms/roster ship, to keep the preset at `src/tailwind/preset.js` with three plugins, 16 font sizes ending at `3xl`, and a `DEFAULT` radius of 8px, so there `text-4xl` emits nothing and the bare `rounded` works.

## values

plugins: forms, typography, the theme plugin, lucideIconsPlugin
font sizes: 2xs, xs, sm, base, md, lg, xl, 2xl, 3xl through 12xl; prose prefix p-2xs through p-4xl
breakpoints: sm 640px, md 768px, lg 1024px, xl 1280px
radius keys: 0 0px, 1 4px, 2 5px, 3 6px, 4 8px, 5 10px, 6 12px, 7 16px, 8 20px, 9 100px, full, none; value `var(--radius-<key>)`
shadows: none, sm, base, DEFAULT, md, lg, xl, 2xl; value `var(--elevation-<key>)`, DEFAULT shares base
extended rather than replaced: spacing from tokens.js, lineHeight tighter 1.15, the semantic colour utilities
still from Tailwind: width, height, and the palette keys inherit, current, transparent, black, white

## how

A preset that replaces is the whole story here. Tailwind keeps the first theme that defines a top-level key, and the theme plugin defines five scales at the top level, so nothing of Tailwind's remains in them. A class from Tailwind's own documentation then compiles to nothing with no error — the class is real, the scale key is gone. At 1.1.0 the radius scale is the sharpest case: it is numeric, so every named radius from older code is dead.

The same rule catches an application config written the obvious way. One font size added under `theme` rather than `theme.extend` wins the merge and deletes the rest. The `content` globs are the other trap: the preset cannot carry them, so an app that skips the spread renders frappe-ui components unstyled.
