---
name: frappe
description: >-
  Use before stating any Frappe, ERPNext, HRMS or frappe-ui behaviour, and after
  learning one. Three verbs: read a verified fact, record a new one, fold a lesson.
  Covers the save and submit sequence, permissions and permlevel, bench install and
  migrate, naming and autoname, scheduler and background jobs, translation, the Desk
  surface, the public site, and the frappe-ui data layer — createResource,
  createListResource, createDocumentResource, useDoc, useList, useCall, useNewDoc, the
  doc store and the Vue directives. Never answer from training data or a web tutorial;
  the installed source is the only authority, and this skill is where its ADDRESS lives — which
  checkout on this machine is the installed one and what version it is. Load it before searching for
  framework source, not after. Also carries the pipes that run against a
  Frappe app — translation scan and gate, version bump, changelog, record stamp,
  DocType schema read and seed dry-run.
---

# frappe

## Read

MUST open this lookup before any Frappe, ERPNext, HRMS or frappe-ui work, not only before answering a
question already asked, and MUST find a fact by one lookup from the skill root, for the words you
would type:

```
python3 tools/ask.py name empty
```

It returns the path of each matching leaf and the trigger phrase that matched, never the whole row.
Exit `0` is a hit, exit `1` is a miss, and a miss prints how to narrow instead of the index.
MUST use it rather than a bare `grep INDEX.tsv`, because a bare grep prints rows thousands of
characters wide with no ranking to narrow them.
MUST open the file in the `path` column of the row that matched, and read only that file.
MUST narrow a wide match with a second word — `python3 tools/ask.py hook order`.
NEVER grep `knowledge/` or `references/` for a fact; a file is named for the subject it settles, and
only the `triggers` column carries the words a reader arrives with.
NEVER read `INDEX.tsv` whole; it holds one row per leaf, chapter and task page, and reading it costs
more than every fact a narrowed grep would find.
NEVER open a second leaf because the first one was thin; a leaf holds ONE subject, so the fact still
missing is another set of trigger words and not the next file in the folder.
MUST read the `source` and `verified` columns as `-` on a leaf and mean it; the release is declared
once in `SOURCES.json` and the source files are listed in the leaf's own `## paths` section.
MUST open those source files at the release `SOURCES.json` names before stating any framework
behaviour.
NEVER answer from training data, from a web tutorial or from a remembered version.
MUST answer only from the installed source or a leaf, a chapter or a task page this tree holds.

## The nine houses

MUST expect one subject per leaf, under the house that owns the subject.
MUST keep a house at ten leaves or more; a house that falls below ten merges into the neighbour whose
subject already contains it, because a house too small to be worth opening is a name and not a home.

| house | answers |
|---|---|
| `knowledge/document/` | what save, submit and cancel run in order, what each hook may still change, how a document gets its name — autoname, naming series — and where a workflow state, transition and Workflow Action are checked |
| `knowledge/desk/` | the Desk surface — workspace, page, list indicator, formatters, what is metadata — and who may run a report, what it may read, and what print adds |
| `knowledge/bench/` | the commands, what install and migrate do to a fixture, a seed, a patch or a custom JSON, how a string is translated and where translation is skipped, and the test case, the runner, the rollback and the test records |
| `knowledge/job/` | when a background job runs, which queue it lands in, what stops it, and what actually sends against what only queues |
| `knowledge/ui/` | frappe-ui — which call refetches, which store is shared, what a reload empties |
| `knowledge/permission/` | who may read or change a record — docperm, role, permlevel, User Permission, the query hooks |
| `knowledge/web/` | the public site — routes, status codes, Jinja, the Web Form and its guards |
| `knowledge/api/` | calling out and being called — whitelisted methods, REST routes, webhooks, credentials |
| `knowledge/accounts/` | ERPNext money — how GL and Payment Ledger rows are built and reversed, what outstanding and status are derived from, the controller chain, taxes and totals, precision, stock reposting, and why a report is only its ledger |

MUST read a CHAPTER under `references/` as ONE verdict comparing two routes, never as a home for a
fact, and MUST reach it by the same grep.
MUST read a TASK PAGE under `tasks/` as the decisions one job forces, in the order the reader meets
them, and MUST start there when the job is known but the vocabulary is not.

## Record

MUST write a leaf the moment a behaviour is settled from source.
NEVER hold a settled fact for task end; the session closes with it unwritten and the next reader pays
for the same read.
MUST build the file to the shape `TEMPLATE.md` declares — frontmatter `name`, `description`,
`product`, then `## paths`, `## rules`, `## how`, and `## values` only where the subject has a table.
NEVER write a line number into a leaf; code moves and the line dies while the file and the symbol
live, so `## paths` names the file and the symbols in it.
MUST merge a correction into the leaf that already holds the subject.
NEVER open a second home for a fact a leaf, a chapter or this file already carries; a correction then
lands in one home and not the other.
MUST record the non-obvious consequence — the behaviour a name or a docstring is wrong about.
NEVER record what the code obviously does.
MUST regenerate both generated files after adding or moving anything:

```
python3 tools/build_index.py index
python3 tools/build_index.py relations
```

NEVER edit `INDEX.tsv` or `RELATIONS.tsv` by hand; both are built from the tree, the suite fails when
the shipped file disagrees with it, and `--check` exits 1 without writing.
MUST give the filename and the `description` the words a future agent will actually type; the index
builds `triggers` from them.
MUST write a quoted block, where one is needed at all, as a fence whose first line is
`# <path from the product root>:<first>-<last>` and whose remaining lines are byte-exact against that
range.
NEVER paraphrase a source line inside such a block and NEVER widen the range so a quote fits; the
gate compares byte for byte and reads a paraphrase as a fabrication.
NEVER add a path to the gate's ignore list and NEVER shorten a citation to stop it complaining; the
gate names the range that moved and the fix is to re-read the source at its new lines.

## Fold

MUST fold a lesson into the owning skill, then delete the leaf in the same commit.
NEVER delete the leaf in a later commit than the fold; the tree between the two states the fact twice
or not at all.
MUST name the folded lessons in that commit subject.

## Verify

MUST read the installed tree, and MUST get its path, its product and its version from one run of
`python3 tools/bench_source.py`, which prints `bench`, `product`, `version` and `source_root`.
NEVER search the disk for the installed tree; an order to read installed source is unfinished until
it names the command that resolves it.
NEVER write a bench path into this file, a leaf or a tool; a path is right on one machine and wrong on
every other.
MUST give every grep over framework source `--include` for each file type the question asks about and
`--exclude-dir` for `node_modules`, `.git`, `dist`, `build` and `public`, because the unguarded grep for
one question printed 4978962 bytes where the guarded grep printed 8794.
MUST read frappe-ui at `apps/<app>/<ui-root>/node_modules/frappe-ui`.
NEVER cite the first `frappe-ui` a search finds; two apps on one bench ship different versions, so name
the app whose `node_modules` the quote came out of.
MUST confirm the installed version before citing it — read `apps/<app>/<app>/__init__.py` in the bench.
NEVER cite a version remembered from another site or read from a changelog.
NEVER offer a passing test as proof of framework behaviour; the test proves the app, so the proof is
the source.

## Run — `benchx`

MUST treat `benchx` as an AUTHORITATIVE surface this file already documents: call it, and NEVER open
`tools/benchx.py` to learn what it does. The only reason to read that source is a fix TO benchx
itself — a missing signature, a misclassified verb, a wrong refusal.
MUST answer a question about a verb with `benchx :explain <verb>`, a question about the command line
with `benchx :argv <bench args>`, and a question about the target with `benchx :where`.
NEVER run a verb to find out what it does; `:explain` and `:argv` answer without touching the target.
MUST answer `no .benchx.toml found` with `benchx :setup`; the tool is not broken and its source
holds no target, because the target lives in the config the message names.
NEVER read `tools/benchx.py` looking for the bench path; no target is written in it.
MUST run every bench command through `benchx`, which supplies the bench path, the `--site` flag and the
`ssh` line at a call site; the target is declared once in `.benchx.toml` and `benchx` resolves it.
NEVER type a raw `bench` command, and NEVER paste a bench path, a `--site` flag or an `ssh` line at a
call site; each one is a second declaration of a target that is already declared.
MUST run `benchx :setup` then `benchx :check` before the first command on an unfamiliar machine; a
refusal here names the missing key, where raw bench only says it is not a bench directory.
MUST read the verdict line and stop there when it says OK; the excerpt under a FAIL is the lines that
caused it, and the whole transcript is at the log path on the last line.
NEVER open the log path on an OK, and NEVER read a transcript whole on a FAIL; the excerpt under the
verdict is the cause.
MUST treat `SUSPECT` as a failure. It means bench exited zero and its own output says the work did not
happen — a test suite that reported failures, a patch that was skipped, an app that was already there.
MUST read the suite's own summary line, because outside CI `bench run-tests` returns zero on a failing suite.
NEVER read a zero exit as a pass; the exit code is not a verdict, and `SUSPECT` is what says so.
MUST widen `[output] max_excerpt_lines` when an excerpt truncates a cause, and MUST read the widened excerpt.
NEVER name a cause from a truncated excerpt.
MUST name exactly one site for `restore`, `reinstall`, `console`, `run-tests` and
`set-maintenance-mode`; each accepts it and then acts on the FIRST site alone, silently, which is why
benchx refuses the pair.
NEVER pass `--site all` to one of those five; it is destructive against every site at once.
MUST treat `no known signature matched` as a real answer — the classifier missed, the failure is still
there — and MUST add the signature to `tools/benchx.py` once its cause is known.
NEVER read `no known signature matched` as no failure.
MUST give `benchx` the dev Administrator password once — `$BENCHX_ADMIN_PASSWORD`, or
`safety.dev_admin_password` in an ignored `.benchx.toml` — and MUST leave the call site without one;
benchx ships no default and REFUSES `new-site`, `restore` and `reinstall` on `dev` until it holds one,
because an omitted password is not "no password" — frappe falls back to a value the operator never
chose, and a test site nobody can log into has to be rebuilt.
MUST prefer the environment variable over the file wherever the tree is published or shared; benchx
pins the value at the ARGV of one invocation and redacts it out of the transcript on the way to disk.
MUST supply the `staging` and `production` password yourself; benchx refuses to.
NEVER declare `safety.dev_admin_password` outside `dev`; benchx never supplies a password there, so the
key promises one it will not give and is reported as a problem rather than ignored.
NEVER flip `safety.allow_destructive` to get past one refusal; it is machine-wide, not per-command, so
it stays on for every command after it.

| call | does |
|---|---|
| `benchx :setup --kind ssh --env production --host … --user … --key … --site …` | declare the target from flags |
| `benchx :setup --env dev --admin-password …` | declare the dev Administrator password; without one benchx refuses to create a site |
| `benchx :where` | the resolved target, its environment, and every verb blocked there |
| `benchx :check` | prove the config resolves, then run `bench version` |
| `benchx :explain <verb>` | what benchx would do with it, without running it |
| `benchx :argv <bench args>` | the exact command line it would run, printed and not run |
| `benchx :help` | the seven own verbs; everything without a leading colon is bench's, verbatim |
| `benchx <bench args>` | run it at the target, answer with a verdict |
| `benchx :lane new [--name <id>] [--db-root-password …]` | create this agent's own site, install the target's declared apps, pin it |
| `benchx :lane drop [--name <id>] [--db-root-password …]` | drop the agent's own lane site; refuses every other site by name |
| `benchx :lane ls` | list every `lane-*.localhost` site on the resolved bench, with its size and its age |

MUST pass `--confirm <site>` to `migrate` on `staging` and `production`; it runs patches and schema
changes against a live database and takes NO backup of its own.
NEVER start that `migrate` without a backup taken outside benchx.
MUST declare `target.env`; it, not a boolean, decides what may run. `dev` runs anything the switch
allows; `staging` and `production` refuse a destructive verb until the site name is typed at the call
site as `--confirm <site>`, because a confirmation given by reflex has confirmed nothing.
MUST read the `blocked` line of `benchx :where` before promising an operator that a command is safe.
MUST treat a verb absent from that line as destructive; benchx blocks every verb it does not know.
NEVER read a verb's absence from `blocked` as permission to run it.
MUST audit a remote target with `benchx :argv` before trusting it, rather than by reading the code and
copying the command line into your head; the ssh branch builds a SHELL STRING where the local branch
builds an argv, so it is the one composition a local success cannot vouch for.
MUST reach benchx's own verbs through a LEADING COLON; a bare word reaches bench itself. `bench init`, `bench setup`
and `bench doctor` are real commands, and reserving their names made them unreachable.
NEVER type a benchx verb without its colon; `benchx setup` reaches `bench setup` and runs it.
MUST keep `env` at what the machine actually is.
NEVER lower `target.env` to reach a blocked verb; the environment is a fact, not a lever.

## Lane — one agent, one site

MUST read a LANE as four things bound together: its own git worktree, its own `.benchx.toml`
inside that worktree, its own site named `lane-<id>.localhost`, and its own log directory.
NEVER read an agent as holding a lane when it shares any one of those four with another agent.
MUST create a lane with `benchx :lane new [--name <id>]`; it derives `<id>` from the basename of
the current git worktree when `--name` is omitted, installs the apps the resolved target already
declares, and writes `.benchx.toml` in the CURRENT directory so every later `benchx` call from
that worktree targets the lane with no flag.
MUST read a REFUSAL from `:lane new` naming a site that already exists as final; a lane is never
reused, and re-running it is not a retry, it is a second agent about to share the first one's site.
MUST drop a lane with `benchx :lane drop [--name <id>]`; it refuses, non-zero exit, naming the
site, unless the site matches `lane-*.localhost` — every other site, `apex.localhost` and
`ci.localhost` included, is unreachable by this verb.
NEVER pass `:lane drop` a `--name` expecting it to reach a non-lane site; the verb derives
`lane-<id>.localhost` from `--name` exactly as `:lane new` does and refuses anything else.
MUST supply the database root password to `:lane new` and `:lane drop` through
`$BENCHX_DB_ROOT_PASSWORD` at the call; benchx passes it to `new-site` and `drop-site` as
`--db-root-password`, redacts it from the transcript, and never writes it into the pinned
`.benchx.toml`, because bench otherwise prompts for it on a stdin benchx closes and fails.
MUST run `benchx run-tests` on `dev` against a lane site; benchx runs it when the one site it reaches
matches `lane-*.localhost` and refuses it on every other site and every other env unless
`safety.allow_destructive` is set.
MUST list lanes with `benchx :lane ls`; it prints every `lane-*.localhost` site on the resolved
bench with its size and its age, so an abandoned lane is visible.
MUST forbid `apex.localhost` to every agent; it is a hand-maintained demo site, and changes on it
are tried by hand rather than through automation.
MUST forbid two agents sharing `ci.localhost` at any one time; the suite writes test records there,
and a second runner rebuilds the records the first one is reading.
MUST name the agent's lane in a subagent brief the same way the brief names its write scope.
MUST require the agent to drop its own lane with `benchx :lane drop` before it returns, and MUST
require it to report the drop command and its exit code as evidence in the same reply.
NEVER accept a subagent's report of a finished task while its lane is still listed by
`benchx :lane ls`.

## Pipe — `frappe-pipes`

MUST run every one of these through `tools/frappe-pipes <verb>`, the only home they have.
MUST run it from the project root, or pass `--root`; it resolves the app from `.ctl.toml`, then
`sites/apps.txt`, then a `*/modules.txt`, and refuses when none of the three names one.
NEVER answer a refusal by removing the input it named; `changelog` rejects a headline the operator
cannot check, `bump` rejects a version with no `--kind`, and `seed` rejects an unknown key by name, and
each of the three names the field to fix.
MUST run `translates`, `check-translations`, `arabic-lint`, `arabic-judge-pack` with
`arabic-judge-verdict`, `dir-check`, `ui-rules`, `model-audit`, `stamp --changed`, `removals`,
`bump-smart`, `bump` and `changelog`, in that order, before every commit that changes app source, and MUST record each exit code.
MUST pass `--base` the commit of the last released version to `arabic-lint`, `arabic-judge-pack` and
`removals`, because their scope is every string and every removal since that release.
MUST run `removals --base <last release> --evidence <file>` before `bump`, and MUST treat its exit `2`
as a blocked release, because a field, settings field, hook entry, whitelisted method, property setter,
fixture or list column the diff drops can still have a reader on prod — a Server Script, Client Script,
Report, Notification, Print Format, a salary formula or an outside process over the API.
MUST fill each `removals` evidence line from a read-only prod read the server session ran, naming the
prod surface read in `consumer_check`; a removal without that line blocks the release, and exit `3` is
a broken gate.
MUST treat exit `1` from `arabic-lint`, `arabic-judge-verdict`, `dir-check` or `ui-rules` as a blocked
push, and exit `2` as a broken gate whose control or data failed; NEVER push on either.
MUST pass `--base` the commit of the last released version to `ui-rules` before a release.
MUST run `ui-rules` with no `--base` to audit the whole app.
MUST answer a `ui-rules` hit by moving the condition into the DocType JSON key the hit's `suggest:` names
(`depends_on`, `read_only_depends_on` or `mandatory_depends_on` with `eval:`), or into the Dialog field
definition for a `dialog_*` rule.
MUST add a `ui-rules` exemption only as a `~/.claude/data/ui-rules/whitelist.tsv` row naming file, rule,
fieldname and a reason no `eval:` can meet, such as a condition read from a server call; the gate refuses
a row with no reason or a wildcard, exit `2`.
MUST pass `--site-scripts <jsonl>` the Client Script rows (name, dt, script) the server session exported
read-only, so a site script is judged by the same rules as app source.
MUST hand the judge pack to ONE separate `sonnet` agent with the brief in `docs/arabic-gates.md`; the
agent that wrote the strings NEVER judges them.
MUST run `dir-check` on every surface a Playwright screenshot review opens, at `ar` and at `en`, with
the same `--storage-state`, and `--webform` on every changed web form, because a screenshot reviewer
judges layout and passes a page whose direction is wrong.
MUST add an Arabic pattern, a whitelist entry with its reason, or a fixture only under
`~/.claude/data/arabic-gate/`, because this skill carries no Arabic script.
MUST check, in every translation pass, the frappe, erpnext and hrms strings that the change shows on
the desk — sidebar, workspace, card, report and field labels — and MUST add every one with no Arabic,
or with Arabic that equals its English, to the app's `translations/ar.csv`, because `check-translations`
scans only the app's own strings and passes while those core strings show in English.
MUST paste that verb list into the prompt of every subagent brief that may commit app source, because
a brief that names "the gates that apply" lets the agent skip the release and translation pipes.
MUST write the `changelog` summary and every `--bullet` as one line `<kind>: <what>`, kind one of
`fix`, `feat`, `translate`, `chore`, at most twelve words, the same form as the commit subject.

| call | does |
|---|---|
| `frappe-pipes translates --json` | scan for translatable strings, write the todo report, change no CSV |
| `frappe-pipes translates --apply --apply-file rows.jsonl` | write supplied translations into the CSV |
| `frappe-pipes check-translations --json` | exit 1 while any string is missing or stale; a row keyed in `translations/<lang>.db-callers.jsonl` beside the CSV counts as used, because its caller lives only in a site database |
| `frappe-pipes check-site-desk --site <s> --lang <l> --role <r> [--workspace <w>] [--max-missing N] [--max-unreadable N] [--out <f>]` | scope:Workspace title,link,shortcut,chart,card,header + Workspace Sidebar/Sidebar items + Dashboard + Dashboard Chart + Number Card + Report names a role meets on a site\|resolver:get_all_translations\|db:read_only transaction\|prints:consumed,missing,control:2/2,role_read refusals per card/chart source\|exit:1 missing>max or refused>max-unreadable,2 control missed or zero consumed |
| `frappe-pipes visible-strings --site <s> [--days 90] --out <dir> [--expect-doctype <d>] [--expect-string <t>] [--write-control]` | population:q1 DocTypes with Version or View Log activity by users other than Administrator and Guest in the window,q2 workspaces+Workspace Sidebar+Desktop Icon,q3 Report and Page opens from Route History and Access Log report_name (`q3\|unknown\|<reason>` when none),q4 the site's installed app order,q5 Custom Field and Property Setter labels plus `q5\|counts` and `q5\|site_made` (custom_field and property_setter rows whose origin is the site) summary lines\|writes:population.md,strings.jsonl source,context,app,surface,current_ar,supplier,fix_in\|fix_in:afmco_csv when owner and supplier load at or before the anchor app,site_translation otherwise\|db:read_only transaction,rolled back\|feed:`arabic-lint --strings`,`arabic-judge-pack --strings`\|exit:2 control missed or probe broken |
| `frappe-pipes arabic-lint --base <ref> [--head <ref>]` | exit 1 on literal Arabic, second person policy or public-surface text, English clause order, spoken or let-us wording or untranslated English in rows and literals changed since `--base` and in every row a changed line renders; prints `file:line`, rule, text, `control:<caught>/<total>` and `control_origin:` |
| `frappe-pipes arabic-judge-pack --base <ref> --out <f>` | write the changed Arabic strings with English, context, callers and matching `<app>/saudi-register.tsv` entries, mixed with seeded controls, for the separate judge |
| `frappe-pipes arabic-judge-verdict --pack <f> --verdicts <f>` | exit 1 on any non-native verdict, exit 2 on a missing verdict or a missed control |
| `frappe-pipes dir-check --url <u> --lang ar [--webform <u>]` | exit 1 on a wrong page direction, a hardcoded dir or align, left-aligned Arabic, an unisolated LTR token, or a web form that drops `_lang` |
| `frappe-pipes ui-rules [--root <repo>] [--base <ref>] [--site-scripts <f>] [--whitelist <f>]` | scope:app package *.js,*.ts,*.vue (no node_modules, dist, build, hashed `*.bundle.<HASH>.js`) and *.py, plus site Client Script rows\|rules:display,read_only,mandatory,dialog_display,dialog_read_only,dialog_mandatory from toggle_display/enable/reqd, set_df_property and update_docfield_property on hidden/read_only/reqd, df or get_docfield assignment, field-wrapper hide/show/toggle/css display, Python df mutation\|prints:consumed, control:<caught>/<total>, per hit file:line, rule, doctype, field, value, enclosing if, suggest:<metadata key>=eval:, evalable, context:server_callback\|exit:1 hit not whitelisted,2 control missed, zero files consumed or whitelist row refused |
| `frappe-pipes bump X.Y.Z --kind batched` | rewrite the version in `__init__.py`, `pyproject.toml` and `setup.py` |
| `frappe-pipes bump` cap | `bump` exits `2` when the branch already carries `release_cap_per_day` (default 3, set in `.ctl.toml`) `chore: release X.Y.Z` commits dated today; the only bypass is `--owner-quote <id>` found under `~/.claude/data/owner-evidence/`; `bump-smart` prints the count and the cap |
| `frappe-pipes bump-smart --json` | read the diff and propose the semver step, writing nothing |
| `frappe-pipes changelog X.Y.Z --summary … --bullet …` | write the native changelog note and its index |
| `frappe-pipes stamp --changed --dry-run` | list the record JSON git reports as edited |
| `frappe-pipes schema <DocType>` | the shipped shape — mandatory, Select, Link, child tables; no bench |
| `frappe-pipes removals --root <repo> --base <ref> [--head <ref>] [--evidence <f>]` | list every DocType, record, field, settings field, custom field, hook entry, whitelisted method, property setter, fixture file, list column and property-setter hide the diff drops; evidence line `removal:<id> \| consumer_check:<where read on prod> \| result:none\|found:<what>`; exit 0 when each has a prod read with result none, 2 otherwise, 3 on a broken gate |
| `frappe-pipes model-audit --root <repo>` | the model's own defects read from the shipped DocType JSON — dead fields, invalid Link targets, required-Link cycles; writes nothing into the repo it reads |
| `frappe-pipes seed <file>.toml --dry-run --no-site` | resolve every Link and Select, write nothing |

MUST read `changelog` as a FOLD: a second call for the same version MUST keep every bullet an
earlier call already wrote and MUST add the new ones beside them, never replace them; it prints
`lines_in=<old bullets + new bullets offered>` and `lines_out=<bullets kept>` and refuses,
non-zero exit, when a bullet the file already carried would not survive.
MUST let `changelog` refuse a version at or below the app's current `__init__.py` version once
that version carries a `v<version>` git tag, because a note folded under an already-live version
never shows in What's New; MUST NOT refuse the current untagged version or any version ahead of
it, because both are still normal places to keep adding notes.
MUST let `translates --apply` refuse, non-zero exit, when a supplied `source=translation` row
names a string this app's own CSV cannot absorb because frappe, erpnext or hrms ships it — it
names each such string and the `ar.library-judged.tsv` path that settles it — and MUST pass
`--allow-skip` to apply anyway without those rows; it never again drops such a row silently.
MUST read a `VERSION DRIFT` finding from `symbol_check.py` as the detector noticing the bench's
own installed major version differs from the version a leaf or `SOURCES.json` declares; the
installed version from `tools/bench_source.py` is the one to trust, and the declared version is
what to re-verify, never the reverse.

MUST prove a change to any tool with `python3 -m unittest discover -s tests -t tests`.
NEVER edit a test, a baseline or a gate to make that suite green.

## Gates

MUST define at least one `unittest.TestCase` subclass in a new test file; `python3 -m unittest
discover` silently skips a file written as plain `test_*` functions and reports it inside "Ran 0
tests" with no error, while `pytest` still collects and runs that same file.
MUST NOT treat `python3 -m unittest discover -s tests -t tests` alone as proof of a tool change; MUST
also run `grep -L "TestCase" tests/*.py` and require it to print nothing, because that is the check
that the changed test file actually defines a `TestCase` subclass and was not silently skipped.

| command | proves |
|---|---|
| `python3 tools/build_index.py index --check` | `INDEX.tsv` agrees with the tree, writing nothing |
| `python3 tools/build_index.py relations --check` | `RELATIONS.tsv` agrees with the tree, writing nothing |
| `python3 -m unittest discover -s tests -t tests` | the tools and the shape of the tree |
| `grep -L "TestCase" tests/*.py` | every test file defines a `TestCase`, printing nothing on pass |

## Instruction pages

- `docs/benchx.md` — raw bench against benchx, worked judgements; the live surface is `benchx :help`
- `docs/arabic-gates.md` — the three Arabic gates, their exits and the judge brief to paste
- `docs/what-it-costs.md` — the measured comparison against grepping the source directly
