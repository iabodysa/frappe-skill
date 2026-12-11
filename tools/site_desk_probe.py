# Copyright (c) 2026, iabodysa

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

ARABIC = re.compile(r"[؀-ۿ]")
LETTER = re.compile(r"[^\W\d_]")
TAG = re.compile(r"<[^>]*>")
DESK_ESCAPE = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;", "`": "&#x60;", "=": "&#x3D;"}
SIDEBARS = (("Workspace Sidebar", "Workspace Sidebar Item"), ("Sidebar", "Sidebar Item"))
CONSUMED = ("workspaces", "sidebars", "dashboards", "charts", "cards", "reports")
CONTROL = "control"


def header_key(text: str) -> str:
    return "".join(DESK_ESCAPE.get(ch, ch) for ch in html.unescape(TAG.sub("", text)))


def classify(src: str, translations: dict) -> str:
    if ARABIC.search(src):
        return "native"
    if src not in translations:
        return "missing"
    return "same" if translations[src] == src else "ok"


def content_strings(content: str | None) -> list[tuple[str, str]]:
    try:
        blocks = json.loads(content or "[]")
    except ValueError:
        return []
    found = []
    for block in blocks if isinstance(blocks, list) else []:
        text = (block.get("data") or {}).get("text") if isinstance(block, dict) else None
        if not isinstance(text, str) or not text:
            continue
        if block.get("type") == "header":
            found.append((header_key(text), "workspace_header"))
        elif block.get("type") == "paragraph":
            found.append((text, "workspace_paragraph"))
    return found


class Population:
    def __init__(self) -> None:
        self.strings: dict[str, dict] = {}
        self.consumed = dict.fromkeys(CONSUMED, 0)
        self.skipped = 0
        self.dangling: list[str] = []
        self.reach: dict[tuple[str, str], set[str]] = {}
        self.dashboards: dict[str, set[str]] = {}
        self.reports: dict[str, set[str]] = {}

    def add(self, src, surface: str, where: str) -> None:
        if not isinstance(src, str) or not src:
            return
        if not LETTER.search(src):
            self.skipped += 1
            return
        entry = self.strings.setdefault(src, {"src": src, "surfaces": [], "where": []})
        if surface not in entry["surfaces"]:
            entry["surfaces"].append(surface)
        if where not in entry["where"] and len(entry["where"]) < 3:
            entry["where"].append(where)

    def meet(self, kind: str, name: str | None, roles: set[str]) -> None:
        if name:
            self.reach.setdefault((kind, name), set()).update(roles)


def held_roles(roles: list[str]) -> dict[str, set[str]]:
    from frappe.permissions import ALL_USER_ROLE, GUEST_ROLE, SYSTEM_USER_ROLE

    return {role: {role, ALL_USER_ROLE, GUEST_ROLE, SYSTEM_USER_ROLE} for role in roles}


def scoped_workspaces(frappe, named: list[str], held: dict[str, set[str]], errors: list[str]) -> dict:
    from frappe.core.doctype.custom_role.custom_role import get_custom_allowed_roles

    filters = {"public": 1, "is_hidden": 0, "for_user": ["is", "not set"]}
    if named:
        filters["name"] = ["in", named]
    names = frappe.get_all("Workspace", filters=filters, pluck="name", order_by="name asc")
    errors.extend(f"workspace_not_public:{name}" for name in sorted(set(named) - set(names)))
    found = {}
    for name in names:
        doc = frappe.get_doc("Workspace", name)
        allowed = {row.role for row in doc.roles} | set(get_custom_allowed_roles("page", name))
        meeting = {role for role, roles in held.items() if not allowed or roles & allowed}
        if meeting:
            found[name] = (doc, meeting)
    return found


def walk_workspace(pop: Population, name: str, doc, meeting: set[str]) -> None:
    where = f"Workspace:{name}"
    pop.consumed["workspaces"] += 1
    pop.add(doc.title or name, "workspace_title", where)
    for row in doc.links:
        if row.hidden:
            continue
        pop.add(row.label, "workspace_link", where)
        if row.type == "Link" and row.link_type == "Report" and row.link_to:
            pop.reports.setdefault(row.link_to, set()).update(meeting)
    for row in doc.shortcuts:
        pop.add(row.label, "workspace_shortcut", where)
        if row.type == "Report" and row.link_to:
            pop.reports.setdefault(row.link_to, set()).update(meeting)
        if row.type == "Dashboard" and row.link_to:
            pop.dashboards.setdefault(row.link_to, set()).update(meeting)
    for row in doc.charts:
        pop.add(row.label or row.chart_name, "workspace_chart", where)
        pop.meet("Dashboard Chart", row.chart_name, meeting)
    for row in doc.number_cards:
        pop.add(row.label or row.number_card_name, "workspace_card", where)
        pop.meet("Number Card", row.number_card_name, meeting)
    for row in doc.quick_lists:
        pop.add(row.label, "workspace_quick_list", where)
    for text, surface in content_strings(doc.content):
        pop.add(text, surface, where)


def walk_sidebars(frappe, pop: Population, workspaces: dict, modules: dict[str, set[str]]) -> None:
    for parent_type, item_type in SIDEBARS:
        if not frappe.db.table_exists(parent_type):
            continue
        private = frappe.get_meta(parent_type).has_field("for_user")
        fields = ["name", "title", "module"] + (["for_user"] if private else [])
        can_hide = frappe.get_meta(item_type).has_field("hidden")
        item_fields = ["label", "type", "link_type", "link_to"] + (["hidden"] if can_hide else [])
        for sidebar in frappe.get_all(parent_type, fields=fields, order_by="name asc"):
            if private and sidebar.for_user:
                continue
            meeting = set(workspaces[sidebar.name][1]) if sidebar.name in workspaces else set()
            meeting |= modules.get(sidebar.module or "", set())
            if not meeting:
                continue
            where = f"{parent_type}:{sidebar.name}"
            pop.consumed["sidebars"] += 1
            pop.add(sidebar.title or sidebar.name, "sidebar_title", where)
            items = frappe.get_all(item_type, filters={"parent": sidebar.name, "parenttype": parent_type},
                                   fields=item_fields, order_by="idx asc")
            for item in items:
                if item.get("hidden") or item.type == "Spacer":
                    continue
                pop.add(item.label, "sidebar_item", where)
                if item.link_type == "Report" and item.link_to:
                    pop.reports.setdefault(item.link_to, set()).update(meeting)
                if item.link_type == "Dashboard" and item.link_to:
                    pop.dashboards.setdefault(item.link_to, set()).update(meeting)


def walk_dashboards(frappe, pop: Population) -> None:
    for name, meeting in sorted(pop.dashboards.items()):
        if not frappe.db.exists("Dashboard", name):
            pop.dangling.append(f"Dashboard:{name}")
            continue
        doc = frappe.get_doc("Dashboard", name)
        pop.consumed["dashboards"] += 1
        pop.add(doc.dashboard_name or name, "dashboard_title", f"Dashboard:{name}")
        for row in doc.charts:
            pop.meet("Dashboard Chart", row.chart, meeting)
        for row in doc.cards:
            pop.meet("Number Card", row.card, meeting)


def walk_widgets(frappe, pop: Population) -> dict[tuple[str, str], object]:
    docs = {}
    for (kind, name) in sorted(pop.reach):
        if not frappe.db.exists(kind, name):
            pop.dangling.append(f"{kind}:{name}")
            continue
        doc = frappe.get_doc(kind, name)
        docs[(kind, name)] = doc
        if kind == "Dashboard Chart":
            pop.consumed["charts"] += 1
            pop.add(doc.chart_name or name, "dashboard_chart", f"{kind}:{name}")
        else:
            pop.consumed["cards"] += 1
            pop.add(doc.label or name, "number_card", f"{kind}:{name}")
    return docs


def walk_reports(frappe, pop: Population) -> None:
    for name in sorted(pop.reports):
        if not frappe.db.exists("Report", name):
            pop.dangling.append(f"Report:{name}")
            continue
        pop.consumed["reports"] += 1
        pop.add(name, "report_name", f"Report:{name}")


def report_allowed(frappe, report: str | None, held: set[str], readable: set[str]) -> bool:
    from frappe.core.doctype.custom_role.custom_role import get_custom_allowed_roles

    if not report or "Report" not in readable:
        return False
    if frappe.db.get_value("Report", report, "disabled") in (None, 1):
        return False
    allowed = set(get_custom_allowed_roles("report", report)) or set(
        frappe.get_all("Has Role", filters={"parent": report, "parenttype": "Report"}, pluck="role"))
    return not allowed or bool(held & allowed)


def permitted(frappe, kind: str, doc, held: set[str], readable: set[str]) -> tuple[bool, str, str]:
    if "System Manager" in held:
        return True, "-", "system_manager"
    if kind == "Dashboard Chart" and doc.roles:
        allowed = {row.role for row in doc.roles}
        return bool(held & allowed), ",".join(sorted(allowed)), "chart_roles"
    by_report = doc.type == "Report" if kind == "Number Card" else doc.chart_type == "Report"
    if by_report:
        return report_allowed(frappe, doc.report_name, held, readable), doc.report_name or "-", "report_roles"
    return doc.document_type in readable, doc.document_type or "-", "doctype_read"


def role_reads(frappe, pop: Population, docs: dict, held: dict[str, set[str]]) -> list[dict]:
    from frappe.permissions import get_valid_perms

    readable = {role: {p.parent for p in get_valid_perms(roles=list(roles)) if p.parent and p.read}
                for role, roles in held.items()}
    rows = []
    for (kind, name), doc in sorted(docs.items()):
        for role in sorted(pop.reach[(kind, name)]):
            ok, source, rule = permitted(frappe, kind, doc, held[role], readable[role])
            rows.append({"role": role, "kind": kind, "name": name, "source": source, "rule": rule, "read": ok})
    return rows


def run(frappe, request: dict) -> dict:
    from frappe.translate import MERGED_TRANSLATION_KEY, get_all_translations

    errors = [f"role_not_on_site:{role}" for role in request["roles"] if not frappe.db.exists("Role", role)]
    held = held_roles(request["roles"])
    pop = Population()
    pop.dashboards.update({name: set(held) for name in request["dashboards"]})
    workspaces = scoped_workspaces(frappe, request["workspaces"], held, errors)
    modules: dict[str, set[str]] = {}
    for name, (doc, meeting) in workspaces.items():
        walk_workspace(pop, name, doc, meeting)
        if doc.module:
            modules.setdefault(doc.module, set()).update(meeting)
    walk_sidebars(frappe, pop, workspaces, modules)
    walk_dashboards(frappe, pop)
    docs = walk_widgets(frappe, pop)
    walk_reports(frappe, pop)
    pop.add(request["planted"], CONTROL, "control:planted")
    pop.add(request["known"], CONTROL, "control:known")
    lang = request["lang"]
    cache = "hit" if frappe.cache.hexists(MERGED_TRANSLATION_KEY, lang) else "filled"
    translations = get_all_translations(lang)
    rows = [dict(entry, status=classify(src, translations)) for src, entry in sorted(pop.strings.items())]
    return {
        "site": request["site"], "lang": lang, "frappe_version": frappe.__version__,
        "dict_size": len(translations), "cache": cache, "consumed": pop.consumed,
        "skipped_no_letter": pop.skipped, "dangling": pop.dangling, "rows": rows,
        "role_reads": role_reads(frappe, pop, docs, held), "errors": errors,
    }


def main(argv: list[str]) -> int:
    request = json.loads(argv[1])
    out = Path(argv[2])
    import frappe

    frappe.init(site=request["site"], sites_path=request["sites_path"])
    frappe.connect()
    try:
        with frappe.db.read_only():
            result = run(frappe, request)
        result["db_writes"] = frappe.db.transaction_writes
    finally:
        frappe.destroy()
    out.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
