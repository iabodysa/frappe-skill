---
name: list-family
description: frappe-ui/list is a composition family whose columns prop is an array of CSS grid track sizes, not column descriptors; a row needs value for selection, ListRows keys on name then id then index, and virtualization needs rowHeight on List.
triggers: ["frappe-ui list columns", "List columns string array", "ListRow props", "ListRow row prop", "ListRows rowKey", "rowHeight virtualization", "frappe-ui/list", "ListHeaderCell label", "v-model:selection list", "v-model:active list", "my list columns render as text", "passing column objects to List does nothing", "list rows do not line up with the header", "selection checkbox does nothing on my list rows", "virtual list renders every row", "ListRows virtual needs a row height", "responsive list columns breakpoint"]
product: frappe-ui
verified_version: "1.1.0"
---

# frappe-ui/list

## paths

src/molecules/list/index.ts — List, ListRow, ListCell, ListHeader, ListHeaderCell, ListHeaderCellSort, ListRows, ListGroup
src/molecules/list/types.ts — ListColumns, ListColumnsByBreakpoint, ListProps, ListRowProps, ListHeaderCellSortProps, ListDivider
src/molecules/list/ListRows.vue — rowKey, getItemValue, rowHeight
src/molecules/list/ListHeaderCell.vue — prefix, suffix
src/molecules/list/useVirtualRows.ts — useVirtualRows

## rules

MUST import the family from `frappe-ui/list`, a package export of its own, and NEVER from the root entry, which carries none of it.
MUST pass `columns` as an array of CSS grid track sizes shared by the header and every row, such as `['minmax(0,2fr)', '120px']`, and NEVER as objects naming a field or a label.
MUST give a table-style list deterministic track sizes, because each row is its own grid and an `auto` track sizes per row, so rows stop lining up with the header.
MUST pass a breakpoint object with a `base` array where the track template changes with width; each key replaces the whole template, and a key that is not one of the app's Tailwind screens never applies and only warns in development.
MUST hide a cell yourself with matching visibility classes on the header and the rows when a breakpoint drops a track, because changing the track count hides nothing.
MUST pass `value` on every `ListRow` of a list that uses `selectable`, `v-model:selection` or `v-model:active`, because `value` is the row key those models read; `ListRow` takes no `row` prop.
MUST expect a `ListRow` with `route` to render a RouterLink, one with `href` a same-tab anchor, one with only a click listener a button, and any other a plain div.
MUST expect `selectable` to switch a row click from navigating to toggling its checkbox.
MUST expect `ListRows` to key each row on `rowKey` when given, else on the item's `name`, then `id`, then its index.
MUST set `rowHeight` in pixels on `List` before rendering `ListRows virtual`; without it the rows size to content and the component warns that it needs a row height.
MUST pass a column label to `ListHeaderCell` as its default slot, with the `prefix` and `suffix` slots for adornments.
MUST drive sort state yourself on `ListHeaderCellSort`, which is controlled by its `direction` prop and only emits the click.
MUST use the config-driven `ListView` from `frappe-ui/experimental` where per-column formatters, resizable widths or the select banner are needed, because the composition family does not replicate them.

## values

entry: `frappe-ui/list`
columns: `string[]` or `{ base: string[], sm?, md?, lg?, xl?, ... }`
default columns: `['auto', 'minmax(0,1fr)', 'auto']`, the feed template
divider: inset, full, none; default inset with the feed template, full when `columns` is set
ListRow props: route, href, value, onClick
row key order: `rowKey`, then `name`, then `id`, then index
virtualization: needs `rowHeight` on `List`, a number in px
models on List: `v-model:selection` string array, `v-model:active` string

## how

The family is a layout, not a data grid. It shares one track template between the header and each row and leaves the cells to the caller, so nothing in it knows a field name; code written against the older config-driven `ListView`, which took column descriptors, renders no columns and raises nothing.

Decide the shape first. A feed of cards keeps the default template; a table passes fixed or `minmax` tracks; anything that needs the grid to read a column definition belongs on the experimental `ListView` until the composition family reaches it.
