---
name: names-moved
description: frappe-ui 1.x removed or moved names that 0.1.x code still imports — Autocomplete, FeatherIcon, ConfirmDialog, useShortcut, the visibility directive, root ListView and TextEditor — and a removed name or a bare feather icon string fails with nothing on screen.
triggers: ["frappe-ui 1.0 migration", "frappe-ui names moved", "Autocomplete removed", "Combobox MultiSelect", "FeatherIcon removed", "feather icon renders nothing", "ConfirmDialog removed", "useShortcut useKeyboardShortcut", "ListView import frappe-ui experimental", "TextEditor frappe-ui editor", "Badge orange theme", "CommandPalette moved", "initSocket gone", "setConfig plugin config option", "LoadingText lines prop", "PageHeader slots", "Dropdown placement prop", "Dropdown group items", "import from frappe-ui fails after upgrade", "my icon disappeared after upgrading frappe-ui"]
product: frappe-ui
verified_version: "1.1.0"
---

# Names that moved in frappe-ui 1.x

## paths

src/index.ts — vFocus, vOnOutsideClick, useKeyboardShortcut, dialog, toast, ToastProvider, ItemListRow
experimental.ts — ListView, TextEditor, CommandPalette, Calendar, Charts
src/utils/iconString.ts — isLucideIconString
src/utils/plugin.ts — removedOptions
src/components/Badge/types.ts — theme
src/components/LoadingText/types.ts — LoadingTextProps
src/components/Dropdown/types.ts — options, align, side
src/components/PageHeader/PageHeader.vue — slot
src/components/shared/selection/utils.ts — Autocomplete

## rules

MUST replace `Autocomplete` with `Combobox` for one value or `MultiSelect` for several; no export of that name remains.
MUST write a string icon as a `lucide-<name>` class or an emoji, because `FeatherIcon` is gone and a bare feather name such as `home` renders nothing, with one development warning per component and prop.
MUST import `ListView`, the v0 `TextEditor`, `CommandPalette`, the Calendar family and the v1 Charts family from `frappe-ui/experimental`, where each is parked without a stability promise.
MUST read `frappe-ui/editor`, `frappe-ui/charts` and `frappe-ui/list` as the composition-based replacements, and NEVER as new paths for the same components.
MUST open a confirmation with `dialog.confirm` and NEVER import `ConfirmDialog`, which no longer exists.
MUST use `useKeyboardShortcut`; `useShortcut` is not exported.
MUST import directives as `vFocus` and `vOnOutsideClick`; `visibilityDirective` and `onOutsideClickDirective` are not exported.
MUST pass a Badge `theme` from gray, blue, green, amber, red and violet; `orange` is outside the union.
MUST call `setConfig(key, value)` for each setting and build the socket.io connection in the app, because the plugin's `config`, `call` and `socketio` options are dropped with an install-time message and `$call` and `initSocket` are gone.
MUST pass `LoadingText` only `text` or the default slot; it has no `lines` prop.
MUST fill `PageHeader` through its one default slot.
MUST pass `Dropdown` its items as `options`, grouped entries included, and its position as `side` and `align`; it has no `placement` prop.
MUST expect `toast` to be the vue-sonner function extended by frappe-ui and to render only under `ToastProvider`, which `FrappeUIProvider` mounts.
MUST expect frappe-ui 0.1.105, which hrms/frontend and hrms/roster ship, to keep every old name above, so a fix for one app's version breaks the other's import.

## values

Autocomplete: Combobox, MultiSelect
FeatherIcon: `lucide-<name>` class string
ConfirmDialog: `dialog.confirm`
useShortcut: `useKeyboardShortcut`
visibilityDirective: none; `vFocus`, `vOnOutsideClick` exported
ListView, TextEditor v0, CommandPalette, Calendar, Charts v1: `frappe-ui/experimental`
replacement families: `frappe-ui/list`, `frappe-ui/editor`, `frappe-ui/charts`
Badge themes: gray, blue, green, amber, red, violet
plugin options removed: config, call, socketio
LoadingText props: text
Dropdown position props: side, align

## how

Most of these fail quietly rather than at build time. A removed import is caught by the bundler, but an icon string, a prop the component never declared, a plugin option it stopped reading and a theme outside the union all render something plausible or nothing at all. Check the installed version of the app being edited before writing an import: the bench carries 0.1.x and 1.x copies side by side, and the right name depends on whose `node_modules` the component comes from.
