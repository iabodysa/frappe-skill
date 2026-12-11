# Copyright (c) 2026, iabodysa

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from check_translations import scan_calls, string_constants
from site_desk_probe import content_strings

EXCLUDED_USERS = ("Administrator", "Guest")
ARABIC = re.compile(r"[؀-ۿ]")
LETTER = re.compile(r"[^\W\d_]")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
REDACTED = "<redacted-email>"
CODE_EXTS = {".py", ".js", ".html", ".vue"}
LABELLED = {"label", "options"}
SITE = "site"
SYSTEM = "system"
UNMAPPED = "UNMAPPED"
SITE_SUPPLIERS = {"db_translation", "countries"}
WRITE_CONTROL_SQL = "update `tabTranslation` set modified = modified where 1 = 0"
LOGIN_TEMPLATES = (("www", "login.html"), ("www", "login.py"), ("templates", "includes", "login"))


def fix_in(owner: str, supplier: str, order: list[str], anchor: str) -> str:
    if anchor not in order:
        raise ValueError(f"anchor_app_not_installed:{anchor}")
    if owner == SITE or supplier in SITE_SUPPLIERS:
        return "site_translation"
    rank = {app: index for index, app in enumerate(order)}
    limit = rank[anchor]
    owner_before = owner == SYSTEM or rank.get(owner, len(order)) <= limit
    supplier_before = supplier in ("none", "native") or rank.get(supplier, len(order)) <= limit
    return "afmco_csv" if owner_before and supplier_before else "site_translation"


def redact(text: str) -> str:
    return EMAIL.sub(REDACTED, text or "")


class Strings:
    def __init__(self) -> None:
        self.rows: dict[tuple[str, str, str], dict] = {}
        self.skipped = Counter()

    def add(self, src, context: str, app: str, surface: str, where: str) -> None:
        if not isinstance(src, str) or not src.strip():
            return
        src, app = src.strip(), app or UNMAPPED
        if not LETTER.search(src):
            self.skipped["no_letter"] += 1
            return
        skip = ""
        if EMAIL.search(src):
            src, skip = redact(src), "personal_name"
        key = (src, context or "", app)
        row = self.rows.setdefault(key, {"source": src, "context": context or "", "app": app,
                                         "surfaces": set(), "where": [], "skip": skip})
        row["surfaces"].add(surface)
        where = redact(where)
        if where not in row["where"] and len(row["where"]) < 3:
            row["where"].append(where)


def layers_for(frappe, lang: str, order: list[str]) -> list[tuple[str, dict]]:
    from frappe.gettext.translate import get_translations_from_mo
    from frappe.translate import get_translations_from_csv

    layers = []
    for app in order:
        merged = dict(get_translations_from_csv(lang, app) or {})
        merged.update(get_translations_from_mo(lang, app) or {})
        layers.append((app, merged))
    db = {}
    for row in frappe.get_all("Translation", fields=["source_text", "translated_text", "context"],
                              filters={"language": lang}):
        db[row.source_text + (":" + row.context if row.context else "")] = row.translated_text
    layers.append(("db_translation", db))
    try:
        from frappe.geo.country_info import get_translated_countries
        layers.append(("countries", dict(get_translated_countries() or {})))
    except Exception:
        layers.append(("countries", {}))
    return layers


def resolve(source: str, context: str, merged: dict, layers: list[tuple[str, dict]]) -> tuple[str, str]:
    if ARABIC.search(source):
        return source, "native"
    for key in ([f"{source}:{context}"] if context else []) + [source]:
        if key in merged:
            supplier = next(name for name, layer in reversed(layers) if key in layer)
            return merged[key], supplier
    return "", "none"


def code_strings(folder: Path) -> set[str]:
    found: set[str] = set()
    paths = [folder] if folder.is_file() else sorted(folder.rglob("*")) if folder.is_dir() else []
    for path in paths:
        if not path.is_file() or path.suffix not in CODE_EXTS or path.name.startswith("test_"):
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        scan_calls(content, found, string_constants(content))
    return found


class Site:
    def __init__(self, frappe, days: int) -> None:
        from frappe.utils import add_days, now_datetime

        self.frappe = frappe
        self.cutoff = add_days(now_datetime(), -days)
        self.args = {"ex": EXCLUDED_USERS, "c": self.cutoff}
        self.mod_app = dict(frappe.db.sql("select module_name, app_name from `tabModule Def`"))
        self.dt_mod = dict(frappe.db.sql("select name, module from `tabDocType`"))

    def columns(self, table: str) -> set[str]:
        return {row[0] for row in self.frappe.db.sql(f"show columns from `tab{table}`")}

    def app_of(self, module) -> str:
        return self.mod_app.get(module or "") or UNMAPPED

    def module_path(self, module) -> Path | None:
        try:
            return Path(self.frappe.get_module_path(module))
        except Exception:
            return None


def activity(site: Site) -> tuple[dict, set[str], dict]:
    sql = site.frappe.db.sql
    per_dt: dict[str, dict] = {}
    users: set[str] = set()
    consumed = {}

    def add(dt, user, kind, n):
        entry = per_dt.setdefault(dt, {"versions": 0, "views": 0, "users": set()})
        entry[kind] += int(n)
        entry["users"].add(user)
        users.add(user)

    rows = sql("select ref_doctype, owner, count(*) from tabVersion where owner not in %(ex)s "
               "and creation >= %(c)s group by ref_doctype, owner", site.args)
    consumed["version_groups"] = len(rows)
    for dt, user, n in rows:
        add(dt, user, "versions", n)
    viewer = "viewed_by" if "viewed_by" in site.columns("View Log") else "owner"
    rows = sql(f"select reference_doctype, {viewer}, count(*) from `tabView Log` where {viewer} not in %(ex)s "
               f"and creation >= %(c)s group by reference_doctype, {viewer}", site.args)
    consumed["view_log_groups"] = len(rows)
    for dt, user, n in rows:
        add(dt, user, "views", n)
    return per_dt, users, consumed


def report_or_page(route: str, pages: set[str]) -> tuple[str, str] | None:
    parts = [p for p in (route or "").split("/") if p]
    if len(parts) >= 2 and parts[0] == "query-report":
        return "Report", parts[1]
    if len(parts) >= 4 and parts[0] == "List" and parts[2] == "Report":
        return "Report", parts[3]
    if parts and parts[0] in pages:
        return "Page", parts[0]
    return None


def opened(site: Site) -> tuple[list, str, dict]:
    frappe, sql = site.frappe, site.frappe.db.sql
    report_mod = dict(sql("select name, module from tabReport"))
    page_mod = dict(sql("select name, module from tabPage"))
    hits: Counter = Counter()
    consumed = {}
    reasons = []
    if frappe.db.table_exists("Route History"):
        rows = sql("select route, count(*) from `tabRoute History` where user not in %(ex)s "
                   "and creation >= %(c)s group by route", site.args)
        oldest = sql("select min(creation) from `tabRoute History`")[0][0]
        consumed.update(route_history_routes=len(rows), route_history_oldest=str(oldest or "-"))
        for route, n in rows:
            found = report_or_page(route, set(page_mod))
            if found:
                hits[found] += int(n)
        if not rows:
            reasons.append("route_history_empty_in_window")
    else:
        reasons.append("route_history_table_absent")
    if frappe.db.table_exists("Access Log"):
        cols = site.columns("Access Log")
        user = "user" if "user" in cols else "owner"
        for field, kind in (("report_name", "Report"),):
            if field not in cols:
                continue
            rows = sql(f"select {field}, count(*) from `tabAccess Log` where {field} is not null and {field} != '' "
                       f"and {user} not in %(ex)s and creation >= %(c)s group by {field}", site.args)
            consumed[f"access_log_{field}"] = len(rows)
            for name, n in rows:
                hits[(kind, name)] += int(n)
    out = []
    for (kind, name), n in sorted(hits.items()):
        known = report_mod if kind == "Report" else page_mod
        if name not in known:
            consumed["unknown_names"] = consumed.get("unknown_names", 0) + 1
            continue
        out.append([kind, name, n, site.app_of(known[name])])
    reason = "" if out else ("no_report_or_page_route_in_window:" + ",".join(reasons or ["route_history_has_no_report_route"]))
    return out, reason, consumed


def workspaces(site: Site, users: set[str], strings: Strings) -> list:
    frappe = site.frappe
    rows = []
    meta = frappe.get_meta("Workspace")
    for ws in frappe.get_all("Workspace", fields=["name", "module", "label", "public", "owner"], order_by="name asc"):
        if not (ws.public == 1 or ws.owner in users):
            continue
        app = site.app_of(ws.module) if ws.module else SITE
        rows.append(["Workspace", redact(ws.name), app, redact(ws.label or "")])
        doc = frappe.get_doc("Workspace", ws.name)
        where = f"Workspace:{ws.name}"
        strings.add(doc.label or doc.title or ws.name, "", app, "workspace_title", where)
        for table, surface in (("links", "workspace_link"), ("shortcuts", "workspace_shortcut"),
                               ("charts", "workspace_chart"), ("number_cards", "workspace_card"),
                               ("quick_lists", "workspace_quick_list")):
            if not meta.has_field(table):
                continue
            for row in doc.get(table) or []:
                if not row.get("hidden"):
                    strings.add(row.get("label"), "", app, surface, where)
        for text, surface in content_strings(doc.content):
            strings.add(text, "", app, surface, where)
    for table, item in (("Workspace Sidebar", "Workspace Sidebar Item"), ("Desktop Icon", None)):
        if not frappe.db.table_exists(table):
            rows.append([table, "ABSENT", "-", "-"])
            continue
        cols = site.columns(table)
        fields = [f for f in ("name", "app", "module_name", "module", "label", "title") if f in cols]
        for rec in frappe.db.sql(f"select {', '.join(fields)} from `tab{table}`", as_dict=True):
            app = rec.get("app") or site.app_of(rec.get("module_name") or rec.get("module"))
            label = rec.get("label") or rec.get("title") or ""
            rows.append([table, redact(rec.name), app, redact(label)])
            strings.add(label, "", app, "desktop_icon" if item is None else "sidebar_title", f"{table}:{rec.name}")
            if item and frappe.db.table_exists(item):
                for entry in frappe.get_all(item, filters={"parent": rec.name, "parenttype": table},
                                            fields=["label", "type"], order_by="idx asc"):
                    if entry.type != "Spacer":
                        strings.add(entry.label, "", app, "sidebar_item", f"{table}:{rec.name}")
    return rows


def closure(site: Site, doctypes: list[str]) -> list[str]:
    seen, queue = [], [dt for dt in doctypes if dt in site.dt_mod]
    while queue:
        dt = queue.pop(0)
        if dt in seen or dt not in site.dt_mod:
            continue
        seen.append(dt)
        queue.extend(df.options for df in site.frappe.get_meta(dt).fields
                     if df.fieldtype in ("Table", "Table MultiSelect") and df.options)
    return seen


def customizations(site: Site, doctypes: list[str], shown: set[str]) -> tuple[list, dict]:
    frappe = site.frappe
    rows, owners = [], {}
    if not doctypes:
        return rows, owners
    for table, dt_col, fn_col, value_col, extra, kind in (
            ("Custom Field", "dt", "fieldname", "label", "", "custom_field"),
            ("Property Setter", "doc_type", "field_name", "value", " and property in ('label', 'options')", "property_setter")):
        cols = site.columns(table)
        picked = [c for c in ("module", "is_system_generated") if c in cols]
        prop = ", property" if table == "Property Setter" else ""
        sel = ", ".join([dt_col, fn_col, value_col] + picked) + prop
        for rec in frappe.db.sql(f"select {sel} from `tab{table}` where {dt_col} in %(d)s{extra}",
                                 {"d": tuple(doctypes)}, as_dict=True):
            owner = site.app_of(rec.get("module")) if rec.get("module") else (SYSTEM if rec.get("is_system_generated") else SITE)
            prop_name = rec.get("property", "label")
            owners[(rec[dt_col], rec[fn_col], prop_name if table == "Property Setter" else "field")] = owner
            if prop_name == "label" and rec[dt_col] in shown:
                rows.append([kind, redact(rec[value_col] or ""), rec[dt_col], rec[fn_col], owner])
    return rows, owners


def doctype_strings(site: Site, doctypes: list[str], owners: dict, strings: Strings) -> dict:
    frappe = site.frappe
    folders = {}
    for dt in doctypes:
        app = site.app_of(site.dt_mod[dt])
        meta = frappe.get_meta(dt)
        where = f"DocType:{dt}"
        strings.add(dt, "", app, "doctype_name", where)
        for df in meta.fields:
            if df.hidden:
                continue
            owner = owners.get((dt, df.fieldname, "field")) if df.get("is_custom_field") else app
            label_owner = owners.get((dt, df.fieldname, "label"), owner) or SITE
            strings.add(df.label, dt, label_owner, f"{df.fieldtype.lower().replace(' ', '_')}_label", where)
            if df.fieldtype == "Select" and df.options:
                option_owner = owners.get((dt, df.fieldname, "options"), owner) or SITE
                for option in df.options.split("\n"):
                    strings.add(option, dt, option_owner, "select_option", where)
        path = site.module_path(site.dt_mod[dt])
        if path:
            folders[("doctype", dt)] = (path / "doctype" / frappe.scrub(dt), app)
    return folders


def report_page_strings(site: Site, opened_rows: list, strings: Strings) -> dict:
    frappe = site.frappe
    folders = {}
    for kind, name, _hits, app in opened_rows:
        if not frappe.db.exists(kind, name):
            continue
        doc = frappe.get_doc(kind, name)
        where = f"{kind}:{name}"
        if kind == "Report":
            strings.add(name, "", app, "report_name", where)
            for table in ("columns", "filters"):
                for row in doc.get(table) or []:
                    strings.add(row.get("label"), "", app, f"report_{table[:-1]}", where)
        else:
            strings.add(doc.title or name, "", app, "page_title", where)
        path = site.module_path(doc.module)
        if path:
            folders[(kind.lower(), name)] = (path / kind.lower() / frappe.scrub(name), app)
    return folders


def template_folders(frappe, anchor: str) -> dict:
    folders = {}
    for app, parts in [(anchor, ("www",)), (anchor, ("templates",))] + [("frappe", p) for p in LOGIN_TEMPLATES]:
        folders[("template", f"{app}:{'/'.join(parts)}")] = (Path(frappe.get_app_path(app, *parts)), app)
    return folders


def run(frappe, request: dict) -> dict:
    lang, anchor = request["lang"], request["anchor"]
    site = Site(frappe, request["days"])
    order = list(frappe.get_installed_apps(_ensure_on_bench=True))
    strings = Strings()
    per_dt, users, consumed = activity(site)
    q1 = [[dt, site.app_of(site.dt_mod.get(dt)), d["versions"], d["views"], len(d["users"])]
          for dt, d in sorted(per_dt.items(), key=lambda kv: kv[0] or "")]
    q2 = workspaces(site, users, strings)
    q3, q3_unknown, q3_consumed = opened(site)
    consumed.update(q3_consumed)
    shown = sorted(dt for dt in per_dt if dt)
    reached = closure(site, shown)
    consumed.update(doctypes_reached=len(reached), child_doctypes=len(reached) - len(set(reached) & set(shown)))
    q5, owners = customizations(site, reached, set(shown))
    folders = doctype_strings(site, reached, owners, strings)
    folders.update(report_page_strings(site, q3, strings))
    folders.update(template_folders(frappe, anchor))
    code_files = 0
    for (kind, name), (folder, app) in sorted(folders.items()):
        if not folder.exists():
            continue
        code_files += 1
        for text in code_strings(folder):
            strings.add(text, "", app, f"{kind}_code", f"{kind}:{name}")
    consumed.update(code_folders=len(folders), code_folders_present=code_files,
                    users=len(users), skipped_no_letter=strings.skipped["no_letter"])
    layers = layers_for(frappe, lang, order)
    merged: dict = {}
    for _name, layer in layers:
        merged.update(layer)
    from frappe.translate import get_all_translations
    framework = get_all_translations(lang) or {}
    drift = sum(1 for key, value in merged.items() if framework.get(key, value) != value)
    rows = []
    for (src, context, app), row in sorted(strings.rows.items(), key=lambda kv: tuple(part or "" for part in kv[0])):
        current, supplier = ("", "skipped") if row["skip"] else resolve(src, context, merged, layers)
        rows.append({"source": src, "context": context, "app": app,
                     "surface": ",".join(sorted(row["surfaces"])), "current_ar": current,
                     "supplier": supplier, "fix_in": "skip" if row["skip"] else fix_in(app, supplier, order, anchor),
                     "skip": row["skip"], "where": row["where"]})
    return {"site": request["site"], "lang": lang, "anchor": anchor, "frappe_version": frappe.__version__,
            "days": request["days"], "cutoff": str(site.cutoff), "q4": order, "q1": q1, "q2": q2,
            "q3": q3, "q3_unknown": q3_unknown, "q5": q5, "strings": rows, "consumed": consumed,
            "merge": {"layers": [[name, len(layer)] for name, layer in layers], "merged": len(merged),
                      "framework_dict": len(framework), "drift": drift}}


def write_control(frappe) -> str:
    try:
        frappe.db.sql(WRITE_CONTROL_SQL)
    except Exception as exc:
        return "refused:" + type(exc).__name__
    return "accepted"


def main(argv: list[str]) -> int:
    request = json.loads(argv[1])
    out = Path(argv[2])
    import frappe

    frappe.init(site=request["site"], sites_path=request["sites_path"])
    frappe.connect()
    try:
        with frappe.db.read_only():
            result = {} if request.get("control_only") else run(frappe, request)
            result["db_writes"] = frappe.db.transaction_writes
            result["read_only"] = bool(frappe.db.in_read_only_transaction)
            if request.get("write_control"):
                result["write_control"] = write_control(frappe)
    finally:
        frappe.db.rollback()
        frappe.destroy()
    out.write_text(json.dumps(result, ensure_ascii=False, default=str), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
