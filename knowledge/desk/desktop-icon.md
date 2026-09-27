---
name: desktop-icon
description: A Desktop Icon is a v16 doctype distinct from Workspace; a standard app icon round-trips through export_desktop_icon on every save, and restrict_removal throws rather than silently blocking delete.
product: frappe
---

# Desktop icon

## paths

frappe/desk/doctype/desktop_icon/desktop_icon.json — icon_type, link_type, standard, app, restrict_removal
frappe/desk/doctype/desktop_icon/desktop_icon.py — DesktopIcon, validate, on_update, on_trash, after_rename, export_desktop_icon, check_for_restrict_removal

## rules

MUST expect icon_type to be one of Link, Folder, App, and link_type to be one of Workspace Sidebar, External; nothing else validates in the typing block.
MUST expect on_update to call export_desktop_icon on every save; the export itself writes a file only when standard, app, developer_mode are all set and the write is not an import.
MUST expect on_trash to delete that exported file only when developer_mode is on and both standard and app are set; otherwise on_trash only clears the desktop icon caches.
MUST expect check_for_restrict_removal to throw when restrict_removal is set, naming the icon's label in the message.
MUST expect the desk to draw a Link or App icon from assets/<icon.app>/icons/desktop_icons/<variant>/<scrub(label)>.svg, looked up under the icon's own app field in frappe.utils get_desktop_icon (utils.js), so an svg shipped by another app never reaches an icon whose app is frappe; logo_url is the next fallback.
MUST expect Desktop Icon.icon (the sprite name) to be drawn nowhere on the desk grid; with no shipped svg and no logo_url the tile is the first letter of the label.
MUST expect migrate to skip a shipped desktop_icon JSON whose modified is not newer than the row's, so a same-name row edited on a site keeps its values until the file's stamp passes it; a newer file deletes the row and re-inserts it (import_file_by_path, delete_old_doc), never duplicating it.
MUST expect after_rename to re-export a standard app icon under its new label and delete the file that carried the old one.

## how

A Desktop Icon is not a Workspace; it is its own v16 doctype, and a standard icon shipped by an app is kept in sync with its record through export_desktop_icon rather than through fixtures. Editing a standard icon in developer_mode writes straight back into the app's own icon file on save, and deleting or renaming it moves that file accordingly — so a standard icon edited outside developer_mode changes the database row but leaves the shipped file, and the app's own file, out of sync.
