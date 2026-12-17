"""`tcat-spoke` -- create a spoke or a campaign, and keep it honest afterwards.

Four subcommands, and each exists because something was previously done by hand
and therefore sometimes not done at all:

    init        materialise the skeleton for --kind data|tool|campaign into a new
                directory, write the manifest, fill the placeholders, rename the
                example package, generate CODEOWNERS, record the fingerprint
    codeowners  regenerate CODEOWNERS from the stewards block (--check in CI)
    check       every placeholder filled, manifest present and valid, no drift
    fingerprint the per-package source-digest index (--check in CI)

`init` is deliberately the only thing a newcomer has to run. The previous route
in was "use this template, then hand-edit REPLACE in five files", with nothing
verifying the edit happened; since 2026-09-09 there is no template repository
either -- each standard ships its skeleton (`tcat_data.scaffold`), so a new
repository starts from exactly what the installed standard says.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
from pathlib import Path
from typing import Any

from .schema import CURRENT_SCHEMA_VERSION
from .spoke import (
    CODEOWNERS,
    check_fingerprint,
    write_fingerprint,
    SPOKE_MANIFEST,
    build_codeowners,
    check as check_spoke,
    load_manifest,
)
from .validate import validate
from . import scaffold as _scaffold

_ROLES = ("data_steward", "instrument_owner", "analysis_owner", "pi")

#: Where the toolchain lives, and the copyright line its own repositories carry.
#: A spoke or campaign may live in any account (`init --owner`): links to the
#: standards stay pointed here, while the spoke's own url, copyright holder and
#: citation title become its owner's. Init-only: the owner is never written into
#: a manifest, because the git remote already records it and two records of one
#: fact drift.
HOME_OWNER = "TransientCatalysis"
HOME_COPYRIGHT = "Copyright (c) 2026 A. J. Medford and the TransientCatalysis collaboration"


def _ask(prompt: str, default: str | None = None, *, required: bool = True) -> str:
    suffix = f" [{default}]" if default else ""
    while True:
        try:
            got = input(f"{prompt}{suffix}: ").strip() or (default or "")
        except EOFError:
            raise ValueError(
                f"tcat-spoke init: no answer for {prompt!r} -- stdin is not interactive. "
                "Pass --answers FILE (a JSON object; `tcat-spoke init --help` lists its keys)."
            ) from None
        if got or not required:
            return got
        print("  needed.", file=sys.stderr)


def _ask_choice(prompt: str, choices: tuple[str, ...], default: str) -> str:
    while True:
        got = _ask(f"{prompt} ({'/'.join(choices)})", default)
        if got in choices:
            return got
        print(f"  one of: {', '.join(choices)}", file=sys.stderr)


def _ask_stewards() -> list[dict[str, Any]]:
    print(
        "\nStewards -- who is answerable for this spoke NOW. This generates\n"
        ".github/CODEOWNERS, so a handle here is a real repository permission.\n"
        "At least one needs a GitHub handle, or CODEOWNERS cannot be written.\n"
    )
    out: list[dict[str, Any]] = []
    while True:
        s: dict[str, Any] = {"name": _ask("  name")}
        s["institution"] = _ask("  institution")
        s["role"] = _ask_choice("  role", _ROLES, "data_steward")
        for key, prompt in (("github", "  github handle"), ("orcid", "  ORCID")):
            got = _ask(prompt, required=False)
            if got:
                s[key] = got
        out.append(s)
        if _ask("  add another steward?", "n").lower() not in ("y", "yes"):
            break
    return out


def _default_slug(root: Path) -> str:
    return root.resolve().name


#: The keys `--answers` accepts, so an agent or a script can drive init without a tty.
ANSWER_KEYS = """\
  spoke_id      lowercase, hyphens (default: the directory name)
  name          one line: what it holds, implements, or asks
  owner         GitHub account or org that will hold the repository (default TransientCatalysis)
  stewards      [{"name", "email", "role", "github", "institution", "orcid"}];
                role is one of data_steward, instrument_owner, analysis_owner, pi
  implements    tool spokes only: the HUB tool this implements (e.g. tcat-fit), or
                absent/null for your own tool, declared locally in declarations/
  granularity   data spokes only: lab / student / instrument / campaign / monorepo
  maturity      {"rung": "sandbox" | "working"} (default sandbox)
`kind` and `standard_version` are filled from --kind and the installed standard."""


def _gather(root: Path, answers: dict[str, Any] | None, kind: str | None = None) -> dict[str, Any]:
    if answers is not None:
        answers = dict(answers)
        if kind == "campaign":
            answers.setdefault("kind", "campaign")
        elif kind is not None:
            answers.setdefault("kind", {"tool": "analysis"}.get(kind, kind))
        if answers.get("kind") == "tool":
            answers["kind"] = "analysis"     # the manifest's word for a tool spoke
        if answers.get("kind") != "campaign":
            answers.setdefault("standard_version", CURRENT_SCHEMA_VERSION)
        answers.setdefault("spoke_id", _default_slug(root))
        if answers.get("kind") in ("data", "analysis"):
            answers.setdefault("maturity", {"rung": "sandbox"})
        return answers
    print(f"Creating a {kind or 'spoke'} in {root.resolve()}\n")
    if kind == "campaign":
        return {
            "spoke_id": _ask("Campaign id (lowercase, hyphens)", _default_slug(root)),
            "kind": "campaign",
            "name": _ask("Title -- what the study asks, in one line", required=False),
            "owner": _ask("GitHub account or org that will hold this repository", HOME_OWNER),
            "stewards": _ask_stewards(),
        }
    kind = {"tool": "analysis", "data": "data"}.get(kind) or _ask_choice("Kind", ("data", "analysis"), "data")
    manifest: dict[str, Any] = {
        "standard_version": CURRENT_SCHEMA_VERSION,
        "spoke_id": _ask("Spoke id (lowercase, hyphens)", _default_slug(root)),
        "kind": kind,
        "name": _ask("Human-readable name", required=False),
        "owner": _ask("GitHub account or org that will hold this repository", HOME_OWNER),
        "stewards": _ask_stewards(),
    }
    if kind == "analysis":
        manifest["implements"] = _ask(
            "Hub tool this implements, e.g. tcat-fit (blank: your own tool, declared locally)",
            required=False,
        ) or None
    if kind == "data":
        manifest["granularity"] = _ask(
            "Granularity (lab / student / instrument / campaign / monorepo)",
            "campaign",
            required=False,
        )
    rung = _ask_choice(
        "Default maturity for records that make no claim", ("sandbox", "working"), "sandbox"
    )
    manifest["maturity"] = {"rung": rung}
    return {k: v for k, v in manifest.items() if v not in ("", None)}


def _fill_placeholders(root: Path, manifest: dict[str, Any]) -> list[Path]:
    """Substitute the template's placeholders from the manifest.

    Best-effort and reported: what it cannot infer, `tcat-spoke check` will
    name, which is better than a silent partial fill.
    """
    stewards = manifest.get("stewards") or [{}]
    first = stewards[0]
    subs = {
        "[BRACKETED]": manifest.get("name") or manifest["spoke_id"],
        "[SPOKE NAME]": manifest.get("name") or manifest["spoke_id"],
        "[LAB OR CAMPAIGN NAME]": manifest.get("name") or manifest["spoke_id"],
        "[YOUR NAME, EMAIL]": f"{first.get('name', '')} <{first.get('email', '')}>".strip(),
        "[YOUR LAB / INSTITUTION]": first.get("institution", ""),
        "[WHO APPROVES CALIBRATION CHANGES]": next(
            (s.get("name", "") for s in stewards if s.get("role") == "instrument_owner"),
            "",
        ),
    }
    touched: list[Path] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix not in {".md", ".cff", ".toml", ".py"}:
            continue
        if ".git" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        new = text
        for token, value in subs.items():
            if value:
                new = new.replace(token, value)
        if new != text:
            path.write_text(new, encoding="utf-8")
            touched.append(path.relative_to(root))
    return touched


def _rename_package(root: Path, manifest: dict[str, Any], implements: str | None = "tcat-fit") -> list[str]:
    """Rename the analysis template's example package to this spoke's own.

    The data side needs none of this: a data spoke has no package. The analysis
    side does, and renaming it by hand means a directory move plus edits in
    pyproject.toml, the README, the tool module, two test files, and the CI
    workflow -- seven places, and missing any one of them leaves a spoke that
    installs a package named after the template, or a workflow that
    conformance-checks a command nobody installs.

    Derived from `spoke_id` so the package, the command and the repository share
    a name. Someone implementing a tool other than `tcat-fit` still has to change
    the `--as` argument, and the summary printed at the end says so.
    """
    slug = re.sub(r"[^a-z0-9]+", "_", manifest["spoke_id"].lower()).strip("_")
    slug = re.sub(r"^tcat_", "", slug) or slug     # tcat-echem-fit -> tcat_echem_fit, not tcat_tcat_...
    package = f"tcat_{slug}"
    # A competing implementation of a hub tool takes the hub name plus a suffix;
    # a tool of your own (declared locally) takes its own `tcat-` name.
    command = f"{implements}-{slug.replace('_', '-')}" if implements else f"tcat-{slug.replace('_', '-')}"

    old_pkg, old_cmd = "tcat_spoke_example", "tcat-fit-example"
    if manifest.get("kind") == "campaign":
        old_pkg, old_cmd = "tcat_campaign_example", "tcat-campaign-example"
        command = manifest["spoke_id"]
    src = root / "src" / old_pkg
    if not src.is_dir():
        return []

    changed: list[str] = []
    src.rename(root / "src" / package)
    changed.append(f"src/{old_pkg}/ -> src/{package}/")

    # Build artifacts from an editable install in the template. They describe
    # the OLD package and are regenerated on install, so they are removed rather
    # than rewritten.
    for stale in (root / "src").glob("*.egg-info"):
        shutil.rmtree(stale)
        changed.append(f"removed {stale.relative_to(root)} (stale build artifact)")

    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix not in {".py", ".toml", ".md", ".yml", ".yaml", ".json"}:
            continue
        if ".git" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        new = text.replace(old_pkg, package).replace(old_cmd, command)
        if manifest.get("kind") != "campaign":
            new = _point_at_declaration(new, command, implements)
            new = new.replace('spoke="REPLACE-spoke-name"', f'spoke="{manifest["spoke_id"]}"')
        if new != text:
            path.write_text(new, encoding="utf-8")
            changed.append(str(path.relative_to(root)))

    declarations = root / "declarations"
    template = declarations / f"{old_cmd}.tool.json"
    if template.is_file():
        if implements:
            shutil.rmtree(declarations)
            changed.append("removed declarations/ (this tool is declared by the hub)")
        else:
            template.rename(declarations / f"{command}.tool.json")
            changed.append(f"declarations/{old_cmd}.tool.json -> declarations/{command}.tool.json "
                           "(YOUR declaration: edit it to describe your tool; it never goes to the hub)")
    return changed


def _point_at_declaration(text: str, command: str, implements: str | None) -> str:
    """Point the skeleton's tool, tests and CI at the declaration it is built against.

    The skeleton is written against the hub's `tcat-fit`; a spoke implementing
    another hub tool names that one, and a tool of one's own is checked against
    its local declaration (`tcat-conform --declaration`).
    """
    target = implements or command
    text = text.replace('    name="tcat-fit",', f'    name="{target}",')
    text = text.replace('DECLARED_AS = "tcat-fit"', f'DECLARED_AS = "{implements}"' if implements else "DECLARED_AS = None")
    as_flag = f"--as {implements}" if implements else f"--declaration declarations/{command}.tool.json"
    return re.sub(r"--as tcat-fit(?![\w-])", as_flag, text)


def _fill_citation(root: Path, manifest: dict[str, Any], owner: str = HOME_OWNER) -> bool:
    """Fill CITATION.cff from the manifest.

    Separate from the token substitution because this file is structured rather
    than templated: its placeholders are whole YAML values, and one of them is a
    LIST of authors that has to be rebuilt from the stewards block rather than
    string-replaced. It is also the file most likely to be left unfilled and
    least likely to be noticed, since nothing reads it until somebody tries to
    cite the spoke.
    """
    path = root / "CITATION.cff"
    if not path.is_file():
        return False
    import datetime

    stewards = [s for s in (manifest.get("stewards") or []) if s.get("name")]
    lines = path.read_text(encoding="utf-8").splitlines()
    out: list[str] = []
    name = manifest.get("name") or manifest["spoke_id"]
    skipping_authors = False

    for line in lines:
        if skipping_authors:
            # consume the templated author block
            if line.startswith("  ") or line.startswith("    "):
                continue
            skipping_authors = False

        if line.startswith("title:"):
            # "Transient kinetics" names the collaboration; a study in another
            # domain, in someone's own account, is titled by what it is.
            out.append(f'title: "{name} -- transient kinetics spoke"' if owner == HOME_OWNER
                       else f'title: "{name}"')
        elif line.strip().startswith("REPLACE. What"):
            kind = manifest.get("kind", "data")
            out.append(
                f"  {name}. Replace this with "
                + (
                    "what this spoke implements and which declared tool it conforms to."
                    if kind == "analysis"
                    else "what was measured, on what system, by what method."
                )
            )
        elif line.startswith("date-released:"):
            out.append(f'date-released: "{datetime.date.today().isoformat()}"')
        elif line.startswith("repository-code:") and "REPLACE" in line:
            out.append(f'repository-code: "https://github.com/{owner}/{manifest["spoke_id"]}"')
        elif line.startswith("authors:"):
            out.append("authors:")
            for st in stewards:
                parts = st["name"].rsplit(" ", 1)
                given, family = (parts[0], parts[1]) if len(parts) == 2 else ("", parts[0])
                out.append(f"  - family-names: {family}")
                if given:
                    out.append(f"    given-names: {given}")
                if st.get("institution"):
                    out.append(f"    affiliation: {st['institution']}")
                if st.get("orcid"):
                    out.append(f'    orcid: "https://orcid.org/{st["orcid"]}"')
            skipping_authors = True
        elif line.startswith("    version:") and "0.1.0" in line:
            out.append(f'    version: "{CURRENT_SCHEMA_VERSION}"')
        else:
            out.append(line)

    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return True


def _fill_pyproject(root: Path, manifest: dict[str, Any], owner: str = HOME_OWNER) -> bool:
    """Fill an analysis spoke's pyproject from the manifest.

    The template leaves `name`, `description`, `authors` and the Homepage url as
    valid-but-placeholder values on purpose, so that it installs and
    `tcat-conform` runs before anyone has edited anything -- a template you must
    fix before you can try it is one people abandon at step one. That is the
    right default for the TEMPLATE and the wrong one for a spoke, where it means
    a published package credited to "REPLACE ME".
    """
    path = root / "pyproject.toml"
    if not path.is_file():
        return False
    stewards = [s for s in (manifest.get("stewards") or []) if s.get("name")]
    text = path.read_text(encoding="utf-8")
    before = text

    text = text.replace(
        'name = "tcat-spoke-example"', f'name = "{manifest["spoke_id"]}"'
    ).replace(
        'name = "tcat-campaign-example"', f'name = "{manifest["spoke_id"]}"'
    )
    for placeholder in ('description = "REPLACE -- what this spoke implements, in one line."',
                        'description = "REPLACE -- what this campaign studies, in one line."'):
        text = text.replace(placeholder, f'description = "{manifest.get("name") or manifest["spoke_id"]}"')
    if stewards:
        authors = ", ".join(
            "{ name = \"%s\"%s }"
            % (s["name"], f', email = "{s["email"]}"' if s.get("email") else "")
            for s in stewards
        )
        text = text.replace(
            'authors = [{ name = "REPLACE ME", email = "replace-me@example.com" }]',
            f"authors = [{authors}]",
        )
    text = text.replace(
        "https://github.com/TransientCatalysis/REPLACE",
        f"https://github.com/{owner}/{manifest['spoke_id']}",
    )
    if text != before:
        path.write_text(text, encoding="utf-8")
        return True
    return False


#: A workflow credential block attached to the home org alone, as the campaign
#: skeleton ships it: `git` rewrites github.com/TransientCatalysis/ URLs to carry
#: the token, and nothing else does.
_HOME_CREDENTIAL = re.compile(
    r'^(?P<i>[ \t]*)GIT_CONFIG_COUNT=1 \\\n'
    r'(?P<j>[ \t]*)GIT_CONFIG_KEY_0="url\.https://x-access-token:\$\{HUB_TOKEN\}@github\.com/'
    + re.escape(HOME_OWNER) + r'/\.insteadOf" \\\n'
    r'(?P=j)GIT_CONFIG_VALUE_0="https://github\.com/' + re.escape(HOME_OWNER) + r'/" \\\n',
    re.M)


def owner_credentials(text: str, owner: str) -> str:
    """Attach the CI token to an outside owner's account too, in every home-only block.

    The campaign skeleton ships its workflow in the org's form: the token reaches
    github.com/TransientCatalysis/ and nothing else, which is what the org security
    gate requires (it reads the text and refuses a token beside any other account,
    tcat-campaign-standard#12). A campaign in a student's own account also installs
    tools from that account, so `init --owner` writes the owner's line here, as a
    literal name: the gate never runs outside the org, and a repository moved INTO
    the org later fails it loudly until the line is deleted.
    """
    if owner == HOME_OWNER:
        return text

    def expand(m: re.Match) -> str:
        i, j = m["i"], m["j"]
        return (f"{i}GIT_CONFIG_COUNT=2 \\\n"
                f'{j}GIT_CONFIG_KEY_0="url.https://x-access-token:${{HUB_TOKEN}}@github.com/{HOME_OWNER}/.insteadOf" \\\n'
                f'{j}GIT_CONFIG_VALUE_0="https://github.com/{HOME_OWNER}/" \\\n'
                f'{j}GIT_CONFIG_KEY_1="url.https://x-access-token:${{HUB_TOKEN}}@github.com/{owner}/.insteadOf" \\\n'
                f'{j}GIT_CONFIG_VALUE_1="https://github.com/{owner}/" \\\n')

    return _HOME_CREDENTIAL.sub(expand, text)


def _fill_owner(root: Path, manifest: dict[str, Any], owner: str) -> list[Path]:
    """Make the skeleton its owner's: the spoke's own url everywhere, and -- outside
    the home org -- the copyright line, which would otherwise assign a student's
    work in their own account to a collaboration they are not part of.

    Links to the standards are left alone; they are where the toolchain lives
    whoever owns the spoke. Runs before the citation and pyproject fills, which
    would otherwise have written the home org into the url first.

    Where the copyright line lives depends on the kind. A tool or campaign
    skeleton's MIT `LICENSE` carries it, so `LICENSE*` stays a target here. A data
    skeleton's `LICENSE` is the unedited CC BY 4.0 legal code, which has no slot
    for a holder (and must not be edited, or GitHub stops recognising it), so a
    data spoke names its holder in the README's `## License` section; that file
    is reached through the `.md` suffix, and its `[YOUR LAB / INSTITUTION]`
    placeholder is filled by `_fill_placeholders` and flagged by `tcat-spoke check`.
    """
    import datetime

    url_old = f"https://github.com/{HOME_OWNER}/REPLACE"
    url_new = f"https://github.com/{owner}/{manifest['spoke_id']}"
    holders = [s["name"] for s in (manifest.get("stewards") or []) if s.get("name")]
    holder = f"Copyright (c) {datetime.date.today().year} {', '.join(holders) or owner}"
    touched: list[Path] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or ".git" in path.parts:
            continue
        workflow = ".github" in path.parts and path.suffix in {".yml", ".yaml"}
        if path.suffix not in {".md", ".cff", ".toml"} and not path.name.startswith("LICENSE") \
                and not workflow:
            continue
        text = path.read_text(encoding="utf-8")
        new = text.replace(url_old, url_new)
        if owner != HOME_OWNER:
            new = new.replace(HOME_COPYRIGHT, holder)
            if workflow:
                new = owner_credentials(new, owner)
        if new != text:
            path.write_text(new, encoding="utf-8")
            touched.append(path.relative_to(root))
    return touched


def _write_codeowners(root: Path, manifest: dict[str, Any]) -> bool:
    result = build_codeowners(manifest)
    for f in result.findings:
        print(f"  note: {f}", file=sys.stderr)
    if result.refused:
        return False
    target = root / CODEOWNERS
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(result.text, encoding="utf-8")
    return True


def _fill_campaign_record(root: Path, manifest: dict[str, Any]) -> bool:
    """A campaign's manifest is its campaign.json (tcat-campaign-standard/CAMPAIGN.md):
    fill the schema version, id and title; the pins are written later by
    `tcat-campaign pin`."""
    path = root / "campaign.json"
    if not path.is_file():
        return False
    record = json.loads(path.read_text(encoding="utf-8"))
    # The installed standard's version, as `.standard-version` is for a data
    # spoke: a skeleton's literal goes stale the day the schema moves.
    record["schema_version"] = CURRENT_SCHEMA_VERSION
    record["campaign_id"] = manifest["spoke_id"]
    if manifest.get("name"):
        record["title"] = manifest["name"]
    path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return True


def _write_org_files(root: Path) -> list[Path]:
    """The files the org security gate checks are generated (AGENTS.md, CLAUDE.md,
    SECURITY.md, the dependabot configuration and its auto-merge workflow), written
    by the org's own generator, vendored here as `org_files`. Without them a new
    repository failed its first `security` run, which its own workflow calls."""
    from . import org_files

    root = root.resolve()
    return [p.relative_to(root) for p in org_files.write(root)]


def _cmd_init(args: argparse.Namespace) -> int:
    root = Path(args.path)
    kind = args.kind

    # Only ever into a new or empty directory. Filling a populated directory in
    # place was the route from a cloned template repository, and template
    # repositories no longer exist: a populated directory now holds someone's
    # work, which init would overwrite file by file.
    if kind is None:
        print("tcat-spoke init: --kind data|tool|campaign is required", file=sys.stderr)
        return 1
    if root.exists() and (not root.is_dir() or any(root.iterdir())):
        print(f"tcat-spoke init: {root} is not empty; init writes only into a new or empty "
              "directory", file=sys.stderr)
        return 1
    is_campaign = kind == "campaign"
    target = root / SPOKE_MANIFEST

    # The answers come first, so an unanswered question (a script with no tty and
    # no --answers) leaves nothing behind: half a skeleton in the directory made
    # the corrected re-run refuse it as not empty.
    answers = json.loads(Path(args.answers).read_text()) if args.answers else None
    manifest = _gather(root, answers, "campaign" if is_campaign else kind)

    try:
        written = _scaffold.materialise(kind, root)
    except (LookupError, FileExistsError) as exc:
        print(f"tcat-spoke init: {exc}", file=sys.stderr)
        return 1
    print(f"wrote the {kind} skeleton: {len(written)} files into {root}")
    owner = args.owner or manifest.pop("owner", None) or HOME_OWNER
    manifest.pop("owner", None)
    implements = manifest.pop("implements", None)     # init-only, like owner
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})", owner):
        print(f"tcat-spoke init: --owner {owner!r} is not a GitHub account name", file=sys.stderr)
        return 1

    if is_campaign:
        # No .tcat-spoke.json: the record is the manifest. Everything else that
        # init does for a spoke -- placeholders, citation, package, CODEOWNERS,
        # fingerprint -- a campaign needs too.
        manifest = {**manifest, "kind": "campaign"}
        if _fill_campaign_record(root, manifest):
            print("filled campaign.json (id, title); `tcat-campaign pin .` writes the pins")
        for rel in _fill_placeholders(root, manifest):
            print(f"filled placeholders in {rel}")
        for rel in _fill_owner(root, manifest, owner):
            print(f"made {rel} {owner}'s")
        if _fill_citation(root, manifest, owner):
            print("filled CITATION.cff from the stewards block")
        for line in _rename_package(root, manifest):
            print(f"renamed: {line}")
        if _fill_pyproject(root, manifest, owner):
            print("filled pyproject.toml")
        if _write_codeowners(root, {**manifest, "kind": "analysis"}):
            print(f"wrote {CODEOWNERS}")
        write_fingerprint(root)
        print("recorded .tcat-fingerprint.json")
        for rel in _write_org_files(root):
            print(f"wrote {rel} (generated; the org security gate checks it)")
        print("\nNext, once the toolchain is installed:")
        print(f"  tcat-campaign pin {root}     # record the identities this study runs on")
        print(f"  tcat-campaign check {root}   # the gate, locally and in CI")
        _print_outside_note(owner)
        return 0

    report = validate(manifest, "spoke")
    if not report.ok:
        print(report.render(), file=sys.stderr)
        return 1

    target.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {SPOKE_MANIFEST}")
    # The skeleton's annotated copy-me version of the manifest. Left behind it
    # reads as a second, unfilled manifest, and every newcomer asks which is real.
    stale_template = root / "_tcat-spoke.json.template"
    if stale_template.is_file():
        stale_template.unlink()
    pinned = root / ".standard-version"
    if pinned.is_file() and pinned.read_text(encoding="utf-8").strip() != CURRENT_SCHEMA_VERSION:
        pinned.write_text(CURRENT_SCHEMA_VERSION + "\n", encoding="utf-8")
        print(f"pinned .standard-version to {CURRENT_SCHEMA_VERSION}, the standard installed here")

    for rel in _fill_placeholders(root, manifest):
        print(f"filled placeholders in {rel}")
    for rel in _fill_owner(root, manifest, owner):
        print(f"made {rel} {owner}'s")
    if _fill_citation(root, manifest, owner):
        print("filled CITATION.cff from the stewards block")

    if manifest.get("kind") == "analysis":
        for line in _rename_package(root, manifest, implements):
            print(f"renamed: {line}")
        if _fill_pyproject(root, manifest, owner):
            print("filled pyproject.toml from the manifest")
        if (root / "src").is_dir():
            write_fingerprint(root)
            print("recorded .tcat-fingerprint.json")

    if _write_codeowners(root, manifest):
        print(f"wrote {CODEOWNERS}")
    for rel in _write_org_files(root):
        print(f"wrote {rel} (generated; the org security gate checks it)")

    remaining = check_spoke(root)
    print()
    if remaining:
        print("Still to do:", file=sys.stderr)
        for f in remaining:
            print(f"  {f}", file=sys.stderr)
    else:
        print("Nothing outstanding. Next:")
        print(f"  tcat-validate all {root}" if manifest.get("kind") == "data" else f"  pip install -e {root} && tcat-conform <your command> --as <declared tool>")
    if report.warnings:
        print("\nAdvice on the manifest:", file=sys.stderr)
        for w in report.warnings:
            print(f"  {w.pointer}: {w.message}", file=sys.stderr)
    _print_outside_note(owner)
    return 0


def _print_outside_note(owner: str) -> None:
    """What an outside repository may need that init cannot do for it."""
    if owner == HOME_OWNER:
        return
    print(
        f"\nThis repository lives in {owner}, outside {HOME_OWNER}. The standards and the\n"
        "org's tools are public, so CI installs them with no secret. Only if it comes to\n"
        "depend on a PRIVATE repository, add a repository secret TCAT_HUB_TOKEN holding a\n"
        "token that can read that repository (org secrets do not reach this account):\n"
        f"  gh secret set TCAT_HUB_TOKEN --repo {owner}/<repo>"
    )


def _cmd_codeowners(args: argparse.Namespace) -> int:
    root = Path(args.path)
    manifest = load_manifest(root)
    if manifest is None:
        if (root / CODEOWNERS).is_file():
            print(
                f"{CODEOWNERS} exists but there is no {SPOKE_MANIFEST}, so it was "
                "written by hand and nothing keeps it in step with anyone's "
                "actual role. Run `tcat-spoke init`.",
                file=sys.stderr,
            )
            return 1
        return 0  # not a spoke; not this tool's business

    result = build_codeowners(manifest)
    for f in result.findings:
        print(f"note: {f}", file=sys.stderr)
    if result.refused:
        return 1

    target = root / CODEOWNERS
    if args.check:
        if not target.is_file():
            print(f"{CODEOWNERS} is missing. Run `tcat-spoke codeowners`.", file=sys.stderr)
            return 1
        if target.read_text(encoding="utf-8") != result.text:
            print(
                f"{CODEOWNERS} does not match the stewards block. Run "
                "`tcat-spoke codeowners` and commit the result.",
                file=sys.stderr,
            )
            return 1
        print(f"{CODEOWNERS} matches the manifest")
        return 0

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(result.text, encoding="utf-8")
    print(f"wrote {CODEOWNERS}")
    return 0


def _is_campaign(root: Path) -> bool:
    """A campaign's manifest is its campaign.json; it has no .tcat-spoke.json."""
    return (root / "campaign.json").is_file() and not (root / SPOKE_MANIFEST).exists()


def _cmd_check(args: argparse.Namespace) -> int:
    root = Path(args.path)
    if _is_campaign(root):
        # A campaign is held to the campaign standard's gate, which checks the
        # record, the pins, the notebooks and the fingerprint. This check used to
        # look for a spoke manifest a campaign never has and report "run
        # tcat-spoke init" -- advice that would have overwritten the campaign.
        try:
            from tcat_campaign.cli import main as campaign_main
        except ImportError:
            print(
                f"{root} is a campaign (campaign.json, no {SPOKE_MANIFEST}); its gate is "
                "`tcat-campaign check`, which ships with tcat-campaign-standard and is not "
                "installed here. Nothing was checked.",
                file=sys.stderr,
            )
            return 1
        print(f"{root} is a campaign: delegating to `tcat-campaign check`", file=sys.stderr)
        return int(campaign_main(["check", str(root)]))
    findings = check_spoke(root) + check_fingerprint(root)
    if not findings:
        print("spoke is configured")
        return 0
    for f in findings:
        print(f, file=sys.stderr)
    return 1


def _cmd_fingerprint(args: argparse.Namespace) -> int:
    root = Path(args.path)
    if args.check:
        findings = check_fingerprint(root)
        if findings:
            for f in findings:
                print(f, file=sys.stderr)
            return 1
        print("the recorded digests match the shipped source")
        return 0
    record = write_fingerprint(root)
    for name, entry in record["packages"].items():
        print(f"recorded {name} {entry['version']}+{entry['digest'][:8]} ({entry['files']} modules)")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="tcat-spoke",
        description=(
            "Create a spoke and keep it honest. `init` replaces hand-editing "
            "template placeholders; `check` is the CI gate that nothing was left "
            "unfilled."
        ),
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="materialise a skeleton (new directory) and fill it in: manifest, placeholders, package name, CODEOWNERS, fingerprint",
                       formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("path", nargs="?", default=".", type=Path)
    p.add_argument("--kind", choices=("data", "tool", "campaign"),
                   help="which skeleton to write into a NEW directory; each ships with its standard")
    p.add_argument("--answers", help="a JSON file of answers, so a script or an agent can drive init "
                   "without a terminal. Keys:\n" + ANSWER_KEYS)
    p.add_argument("--owner", help=f"the GitHub account or org that will hold the repository "
                   f"(default {HOME_OWNER}; also `owner` in --answers). Outside the org, the "
                   "spoke's url, copyright and citation are its owner's; the toolchain stays where it is")
    p.set_defaults(func=_cmd_init)

    p = sub.add_parser("codeowners", help="generate .github/CODEOWNERS from the manifest")
    p.add_argument("path", nargs="?", default=".", type=Path)
    p.add_argument("--check", action="store_true", help="fail if it has drifted")
    p.set_defaults(func=_cmd_codeowners)

    p = sub.add_parser("check", help="placeholders filled, manifest present, CODEOWNERS and fingerprint "
                                    "current; a campaign is handed to `tcat-campaign check`")
    p.add_argument("path", nargs="?", default=".", type=Path)
    p.set_defaults(func=_cmd_check)

    p = sub.add_parser(
        "fingerprint",
        help="record each shipped package's version and normalised source digest (--check in CI)",
    )
    p.add_argument("path", nargs="?", default=".", type=Path)
    p.add_argument("--check", action="store_true",
                   help="fail if a recorded digest is not the current source's, so a digest in an "
                        "artifact's provenance could not be traced to a commit. Writes nothing")
    p.set_defaults(func=_cmd_fingerprint)

    args = ap.parse_args(argv)
    try:
        return int(args.func(args))
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
