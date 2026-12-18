---
name: theme
description: Dark mode keys on data-theme on the root element; the first useColorScheme() call writes that attribute from localStorage or the OS, and only the five semantic categories read a CSS variable — every palette class is a frozen oklch value.
triggers: ["darkMode", "useColorScheme", "useResolvedColorScheme", "setColorScheme", "toggleColorScheme", "colorScheme", "resolvedColorScheme", "generateCSSVariables", "generateSemanticColors", "generateColorPalette", "cssVariables", "semanticColors", "addBase", "extend", "no-transition", "dark mode does not switch", "data-theme attribute", "dark mode does nothing when i toggle it", "the switch flips but the page stays light", "why is my app ignoring the system dark setting", "half the page goes dark and the rest stays white", "some buttons keep their light colours in dark mode", "the toggle reports a different mode from what is on the screen", "the page flashes light for a second before it turns dark on load", "the desk theme gets overridden when my component loads", "how do i change one background colour everywhere without editing every component", "my custom colour has no effect on the shared components", "opacity modifier on a semantic colour"]
product: frappe-ui
verified_version: "1.1.0"
---

# The theme

## paths

tailwind/preset.js — darkMode
tailwind/plugin.js — addBase, cssVariables, extend, borderColor
tailwind/colorPalette.js — generateColorPalette, generateSemanticColors, withAlphaPlaceholder
tailwind/tokens.js — cssVariables, semanticColors, colors
src/composables/useColorScheme.ts — useColorScheme, useResolvedColorScheme, setColorScheme, toggleColorScheme, ensureInitialized, applyColorScheme, STORAGE_KEY
src/index.ts — useColorScheme, useResolvedColorScheme

## rules

MUST expect dark mode to key on the attribute selector rather than the media query, so every dark value stays inert until something writes `data-theme="dark"` on the root element.
MUST expect the FIRST `useColorScheme()` call anywhere in the app to write `data-theme` on `<html>`: it reads the localStorage key `theme`, falls back to `system`, persists that value, and follows the OS setting from then on.
MUST call `useResolvedColorScheme()` instead inside a host that already owns `data-theme`, such as Desk; it observes the attribute and the `dark` class and writes nothing.
MUST expect `toggleColorScheme()` to flip the painted scheme and store `light` or `dark`, so a `system` preference is replaced on the first press.
MUST expect a scheme change to add `no-transition` to `<html>` and remove it two animation frames later.
MUST expect five token categories — `surface`, `surface-alpha`, `ink`, `outline` and `outline-alpha` — and a token class to compile to a `color-mix` over the variable with the light value as its fallback, so an opacity modifier such as `/50` works on it.
MUST expect those categories to reach only the utilities the plugin extends, so `text-surface-white` and `bg-ink-gray-8` emit nothing.
MUST expect the bare `border` colour to follow the theme, because `borderColor.DEFAULT` is `var(--outline-gray-1)`.
MUST expect a palette class such as `bg-blue-500` to compile to a literal oklch value, to ignore every variable, and not to change under the dark attribute; the dark shades are published under a `dark-` prefix instead.
MUST expect frappe-ui components to mix the two kinds in one class list, so a token override leaves the palette classes in that component unchanged.
MUST recolour a token by redeclaring its variable in a stylesheet imported after the one carrying the Tailwind base layer, since the base layer declares it under `:root` and `[data-theme="dark"]`.
MUST recolour a palette shade under `theme.extend.colors` in the application's own Tailwind config, since no variable reaches it.
MUST expect frappe-ui 0.1.105, which hrms/frontend and hrms/roster ship, to ship no attribute writer, three token categories (outline, surface, ink) and hex palette values, with the preset under `src/tailwind/`.

## values

dark selector: `[data-theme="dark"]`
attribute writer: `useColorScheme()` on first call; reader only: `useResolvedColorScheme()`
stored preference: localStorage key `theme`, one of light, dark, system
token names per category: surface 125, surface-alpha 15, ink 110, outline 122, outline-alpha 12
token class compiles to: `color-mix(in srgb, var(--<category>-<name>, <light value>) calc(<alpha-value> * 100%), transparent)`
extended utilities: textColor.ink, backgroundColor surface and surface-alpha, gradientColorStops all five, fill ink and surface, stroke.ink, placeholderColor.ink, borderColor DEFAULT and outline and outline-alpha, ringColor and divideColor outline and outline-alpha
palette families: gray, blue, green, red, orange, amber, yellow, teal, cyan, purple, pink, violet, gray-alpha, each also under a `dark-` prefix; white-overlay, black-overlay
emitted rule bodies: `:root` and `[data-theme="dark"]`, added to the base layer

## how

There are two colour systems in one package and the class name is the only thing that tells them apart. A name in the five token categories follows a variable and therefore follows the theme; every other colour name was resolved at build time and will not move whatever the attribute says. A control that goes half dark is a control whose classes were mixed, which is the normal case in this package.

At 1.1.0 the attribute has an owner. The first `useColorScheme()` call restores the stored preference or the OS setting and writes it, so a component that calls it inside a page whose host already set `data-theme` silently replaces the host's choice. Read the scheme with `useResolvedColorScheme()` wherever the page is not yours to theme.
