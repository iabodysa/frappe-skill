---
name: button
description: theme, size and variant are closed unions whose every cell is a class string of semantic tokens written inside the component, so a fifth theme cannot be added from outside and redeclaring a token is the only way to recolour one.
triggers: ["buttonClasses", "withDefaults", "name", "frappe-ui button theme variant", "custom button size", "my custom colour prop on the button does nothing", "why can't i add a new button colour", "the button ignores the class i pass it", "how do i add a fifth style to these buttons", "passing my own colour name to the button breaks the build", "the button looks the same no matter what i pass it", "how do i restyle every button in the app at once", "the hover colour stays the old one after i changed the colour", "i need a button shape this library does not have", "it complains that the value i gave the button style is not allowed"]
product: frappe-ui
verified_version: "1.1.0"
---

# Button

## paths

src/components/Button/Button.vue — buttonClasses, solidClasses, subtleClasses, outlineClasses, ghostClasses, focusClasses, variantClasses, disabledClassesMap, activeClassesMap, isDisabled
src/components/Button/types.ts — Theme, Size, Variant, ThemeVariant, iconProp
src/components/Button/index.ts — Button, ButtonProps
src/utils/iconString.ts — isLucideIconString

## rules

MUST expect `theme`, `size` and `variant` to be closed unions declared in the component's `types.ts`, and NEVER pass a value outside them.
MUST expect the class string for every theme-and-variant cell to be written inside the component, chosen by a map on the variant, with the disabled and the held-pressed state keyed on the pair.
MUST expect a fifth theme or a fifth variant to be impossible from outside: the union refuses the prop and no map carries the cell.
MUST restyle an existing theme by redeclaring the token its classes name, never by editing the component.
MUST expect resting, hover and pressed classes all to name semantic tokens, so a token override moves the hover with the resting state.
MUST write a wrapper component of your own for a shape the grid does not carry, and NEVER expect a new prop to reach the component.
MUST read the component's own index file as its exports: the component and its props type.
MUST expect `icon`, `iconLeft` and `iconRight` to render a `lucide-` class string or an emoji, a component or a render function, and a bare feather name such as `home` to render nothing.
MUST expect `loading` to disable the button the same way `disabled` does.
MUST expect frappe-ui 0.1.105, which hrms/frontend and hrms/roster ship, to carry the sizes sm, md, lg, xl and 2xl and to pass a string icon to `FeatherIcon` there.

## values

theme: gray, blue, green, red
variant: solid, subtle, outline, ghost
size: xs, sm, md, lg
defaults: theme gray, size sm, variant subtle
disabled map: keyed on the theme and variant pair
focus ring: none of its own for gray, `focus-visible:focus-ring-<theme>` for the rest
icon string: `lucide-<name>` or an emoji glyph; anything else renders nothing

## how

The appearance is a finished grid, not a set of style props. Four themes by four variants by four sizes are enumerated in the file, and every cell is a prepared class string, so the question a reader should ask is never "which prop adds my colour" — no prop does — but "which of the sixteen cells is closest, and what does its token resolve to".

That leaves exactly two ways in. Redeclare a token to move every component that names it, or wrap the component to get a shape it does not offer. Editing the file is a third and it is a fork.
