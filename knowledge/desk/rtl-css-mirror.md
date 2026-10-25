---
name: rtl-css-mirror
description: bench build mirrors every app's *.bundle.css through rtlcss into a css-rtl twin and include_style serves that twin to an RTL user, but a Desk page .css and a plain /assets path are served raw and never mirrored, so only logical properties are correct in both homes.
product: frappe
---

# RTL CSS mirror

## paths

esbuild/esbuild.js — build_assets_for_apps, get_all_files_to_build, build_style_files, get_assets_json_path_and_obj
frappe/utils/jinja_globals.py — include_style, bundled_asset, is_rtl
frappe/www/desk.html — app_include_css, include_style
frappe/core/doctype/page/page.py — load_assets
frappe/public/js/frappe/views/pageview.js — frappe.dom.set_style

## rules

MUST expect a hook entry written as a bare bundle name (`apex.bundle.css`) to be served as `rtl_apex.bundle.css` from assets-rtl.json when the user language is RTL.
MUST expect a hook entry that starts with `/assets` to be served as written, with no RTL twin and no build step.
MUST read a Desk page sheet as never mirrored; physical left and right there stay physical under Arabic.
MUST write logical properties (margin-inline-*, padding-inline-*, inset-inline-*, border-inline-*, text-align start/end) in app CSS; rtlcss leaves them unchanged, so one rule set is right in a bundle and in a page sheet.
NEVER set `direction` in a bundle for an LTR island; rtlcss swaps the value. Use a `dir="ltr"` attribute or `<bdi>` in markup.

## values

mirrored: public/**/*.bundle.{css,scss,sass,less,styl} | raw: /assets/<app>/... paths, <page>.css, Web Page css
