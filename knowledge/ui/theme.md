---
name: theme
description: Dark mode waits for something to write data-theme on the root element, and only ink, surface and outline classes read a CSS variable — every other colour class is a frozen hex.
triggers: ["darkMode", "generateCSSVariables", "generateSemanticColors", "generateColorPalette", "resolveColorReference", "addBase", "extend", "lightMode", "themedVariables", "overlay", "neutral", "dark mode does not switch", "data-theme attribute", "dark mode does nothing when i toggle it", "the switch flips but the page stays light", "why is my app ignoring the system dark setting", "half the page goes dark and the rest stays white", "some buttons keep their light colours in dark mode", "the toggle reports a different mode from what is on the screen", "the page flashes light for a second before it turns dark on load", "how do i change one background colour everywhere without editing every component", "my custom colour has no effect on the shared components", "the app gets sluggish after switching themes many times"]
product: frappe-ui
verified_version: "0.1.105"
---

# The theme

## paths

src/tailwind/preset.js — darkMode
src/tailwind/colorPalette.js — generateCSSVariables, generateSemanticColors, generateColorPalette, resolveColorReference
src/tailwind/plugin.js — addBase, extend
src/tailwind/colors.json — lightMode, darkMode, themedVariables, overlay, neutral

## rules

MUST expect dark mode to key on the attribute selector rather than the media query, so every dark value stays inert until something writes `data-theme="dark"` on the root element.
MUST write and remove `data-theme="dark"` yourself; this package ships no composable that writes the attribute, only the preset that reacts to it.
MUST expect exactly three token categories — `outline`, `surface` and `ink` — and a token class to compile to a variable reference with the light value as its fallback.
MUST expect those categories to reach only the utilities the plugin extends, so `text-surface-white` and `bg-ink-gray-8` emit nothing.
MUST expect a palette class such as `bg-blue-500` or `text-red-700` to compile to a literal hex, to ignore every variable, and not to change under the dark attribute, because the dark shades are published under a `dark-` prefix instead.
MUST expect frappe-ui components to mix the two kinds in one class list, so a token override leaves the palette classes in that component unchanged.
MUST recolour a token by redeclaring its variable in a stylesheet imported after the one carrying the Tailwind base layer, since the base layer declares it.
MUST recolour a palette shade under `theme.extend.colors` in the application's own Tailwind config, since no variable reaches it.

## values

dark selector: `[data-theme="dark"]`
attribute writer: none shipped; the consuming app writes and removes it
token categories: outline 16 names, surface 32 names, ink 27 names
token class compiles to: `var(--<category>-<name>, <light hex>)`
extended utilities: textColor.ink, backgroundColor.surface, fill.ink, fill.surface, stroke.ink, placeholderColor.ink, borderColor.outline, ringColor.outline, divideColor.outline
palette families: gray, blue, green, red, amber, orange, yellow, teal, cyan, purple, pink, violet, each also under a `dark-` prefix
emitted rule bodies: `:root` and `[data-theme="dark"]`, added to the base layer

## how

There are two colour systems in one package and the class name is the only thing that tells them apart. A name in the three token categories follows a variable and therefore follows the theme; every other colour name was resolved to a hex at build time and will not move whatever the attribute says. Before recolouring anything, read the component's class list and count which kind each class is — a control that goes half dark is a control whose classes were mixed, which is the normal case in this package.

Dark mode itself is not automatic. The preset compiles both the light and the dark rule body, but nothing in this package writes `data-theme="dark"` on any element, so a page that ships the preset and never sets the attribute itself has a fully compiled dark palette that never applies.
