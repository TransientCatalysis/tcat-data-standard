# Changelog

Through 2026-10-12 a heading named the STANDARDS version and the entry stated the package
version beside it (they have been separate numbers since 0.6.1); each heading now names both,
read from the release commits. The 2026-11-12 entry is a package release that leaves the
standards at 0.12.0.

## Package 0.15.0 (standards 0.15.0) — schema 0.11.0: a pin may name a third-party Python package (2026-12-21; awaits the PI's written approval)

**Schema `0.11.0` is minted and `0.10.0` is frozen** (checksum manifest `tests/data/schema-0.10.0-frozen.sha256.json`). Additive and optional: every 0.10.0 record means the same under 0.11.0. The standards version and the package version both move to 0.15.0, as at every earlier schema mint. Requested for John Kitchin's discopt campaign (`tcat-campaign-identifiability-discopt`), whose record could name discopt, discopt-doe and discopt-mkm only as bare strings.

- **`campaign.spokes[].version` accepts a PEP 440 version** through the new def `package_version` (`defs/common.schema.json`): semver, or a PEP 440 public version in canonical form (`0.17.1.dev0`, `2.0rc1`, `1.4.post2`, `1!3.0`). Python packages are versioned by PEP 440, not semver, so a third-party library could not be pinned. Only the canonical spelling is accepted, because a pin is compared as the literal string it was written from; a local `+label` names a build rather than a release and is refused. `semver` itself is unchanged and still types every schema version.
- **`campaign.spokes[].import`** (optional, library pins): the Python import name when it is not the pin's name with `-` replaced by `_`, e.g. `discopt.doe` for discopt-doe, a plugin installed as a namespace subpackage. A dotted module path. Absent, the import name is derived as before.
- **Validator** (advisory): `import` on a pin whose kind is not `library` is a warning (it is ignored there: a tool pin is checked by running its command), never an error.
- Examples, fixtures and the skeleton's example documents regenerated (schema_version only).

Spokes that have to do something: none. `tcat-campaign-standard` reads `import` (its own PR); a record using either addition declares 0.11.0 and validates only once this is merged.

## Package 0.14.0 (standards 0.14.0) — schema 0.10.0: pair fractions between site types (2026-12-08)

**Schema `0.10.0` is minted and `0.9.0` is frozen** (checksum manifest `tests/data/schema-0.9.0-frozen.sha256.json`). Additive and optional: every 0.9.0 record means the same under 0.10.0. The standards version and the package version both move to 0.14.0, as at every earlier schema mint (approved by the PI 2026-12-08).

- **`mechanism.site_pairs`** (model-spec): for a mechanism on several site types, `{"sites": [a, b], "fraction": c}` entries giving c_ab, the fraction of all ORDERED neighbour pairs, per total site, that are (a, b). A two-site step on the ordered placement (a, b) has its rate per total site weighted by c_ab in both directions; a one-site step on type a by the site fraction f_a (`sites[].density`, normalised). Pair counts rather than per-site neighbour shares, because shares w(b|a) balance against w(a|b) only when the types have equal coordination, and step and hollow sites do not. Random mixing is c_ab = f_a f_b; segregated is c_aa = f_a, c_ab = 0.
- **Validator** (`_site_pair_errors`, errors): every name a declared site; c_ab = c_ba within 1e-9 (either order once, or both equal; an ordered pair given twice is an error); the ordered pairs sum to 1 within 1e-9, a hetero pair counting once in each order. 0 <= c <= 1 and the two-site shape are schema rules.
- **Descriptions** for `sites[].name` (the typed free-site token, `*s`, in equations of a multi-site mechanism), `sites[].density` (normalised to the site fractions that weight rates) and `adsorbates[].site` (coverage is a fraction of that type).
- **Example** `examples/model-spec-rwgs-two-site.json`: the reverse water-gas shift on step and hollow sites with an illustrative lattice count (f = 0.2/0.8, c_ss = c_sh = 0.125, c_hh = 0.625). Examples, fixtures and the skeleton's example documents regenerated (schema_version only).

Spokes that have to do something: none. tcat-kinetics reads the field on its branch of the same name (multi-site mean-field kinetics); a specification using it declares 0.10.0 and validates only once this is merged.

## Package 0.13.0 (standards 0.13.0) — date-free parent hashing (2026-12-04)

**Normative: a parent's date no longer enters a child's id** (`tcat_data.ids`, STANDARD.md "The hash rule is normative"). `compute_artifact_hash` hashes each input artifact id, or `art://` reference, without its `YYYY-MM-DD` segment; other inputs pass through unchanged. Before, the same computation re-run on another day minted a different id for every derived artifact, because each parent id carried the day it was recomputed; the clean-room re-run of the synthetic example on 2026-12-04 reproduced every number and every raw-data id but changed every calibration, band and fit id. Every derived id changes once. Raw-data ids do not. A stochastic parent's realizations from different days now give their children one id. Schema unchanged (0.9.0). Decided by the PI 2026-12-04.

## Package 0.12.0 (standards 0.12.0, unchanged) — tooling, not standards (2026-11-12)

**Packaging, ready for an index (no upload yet).** The version is single-sourced from
`tcat_data.__version__` (`pyproject.toml` reads it); the licence is the SPDX expression `MIT`
with both licence files shipped; classifiers name the supported Pythons. A `setup.py` build hook
writes `tcat_data/_tcat_build.json` (the commit a wheel was built from, and whether the package
was dirty) into every wheel and sdist, so a wheel install can name its commit; an editable
install is unchanged. `tcat-spoke init` asks its questions before writing anything, so a script
with no terminal and no `--answers` gets a one-line error and an untouched directory.

**`tcat-spoke init` makes a repository that passes the org's gates on its first run.**
- It writes only into a new or empty directory: filling a populated directory in place was the
  route from a cloned template repository, and template repositories no longer exist. Template
  mode is gone with it (`.tcat/IS_TEMPLATE` in `init` and `check`), as is `init --force` and the
  fingerprint check's message about the pre-digest file format.
- It writes `AGENTS.md`, `CLAUDE.md`, `SECURITY.md`, `.github/dependabot.yml` and
  `.github/workflows/dependabot-automerge.yml` with the org's generator, vendored byte-identical as
  `tcat_data.org_files` (a test fails when it differs from the org's copy; it finds that copy via
  `TCAT_ORG_TOOLING` or a sibling checkout, and refuses when it cannot), and deletes the skeleton's
  `_tcat-spoke.json.template` once the manifest exists. A campaign's `campaign.json` is stamped
  with the installed schema version.
- `tcat-spoke check` on a campaign runs `tcat-campaign check` (refusing loudly when that is not
  installed) instead of asking for a spoke manifest a campaign never has.
- The data skeleton's actions are pinned to commits, and no skeleton tells anyone to make a
  repository private or to find a token: the toolchain is public, and a token is needed only for a
  private dependency.

**`tcat-validate all` fails on input it could not read.** A corrupt `.tcat-spoke.json`, a
`.json` file that does not parse, a path that does not exist, and a tree holding no tcat
document are now errors; each used to exit 0 (the manifest was treated as absent, the file as a
SKIP, the empty walk as "0/0 passed"). `validate()` reports a non-object document at the root and
a non-string `schema_version` at `/schema_version` instead of raising.

**The stub converter package is removed** (`tcat_data.converters`: `Converter`,
`ConversionResult`, `NotImplementedConverter`, `register`, `registry`, `find_converter`, and the
three stubs). No code imported it; instrument converters live in `tcat-ingest`, which names
its own. No schema change.

**`tcat-spoke init --owner <account>` gives a campaign's CI its owner's credential**
(tcat-campaign-standard#12; PI, 2026-10-12: students drive their own campaigns). The campaign
skeleton's workflow now attaches the CI token to `github.com/TransientCatalysis/` alone, which is
what the org's security gate requires; outside the org, init writes the owner's account into
each credential block by name (`owner_credentials`), so tools in a student's own account still
install. No schema or standards change.

**The DOE award number replaces the solicitation number** (PI, 2026-10-19). The project's award
is DE-SC0026638; DE-FOA-0003612, used until now as `funding[].award`, is the funding
opportunity it answered. Changed in the README acknowledgment, STANDARD.md's Identity section,
`make_examples.py`, and the regenerated examples and fixtures. **Frozen schema versions keep
their old `award` example annotation** (0.1.0–0.8.0 are never edited); 0.9.0's
`defs/common.schema.json` `funding.items.properties.award.examples` says `DE-SC0026638`.
Records that already carry the FOA number stay valid: `award` is a free string. No spoke has to
do anything.

## Standards 0.12.0 (package 0.11.0) — 2026-10-12 · schema 0.9.0

Decided by the PI 2026-10-11 (tcat-tool-standard#16, #17, #22; tcat-data-standard#11, #12, #13);
the PR awaits approval (COLLABORATION.md section 5). Package 0.11.0. `0.8.0` frozen with a
checksum manifest and added to the retention test; examples and fixtures regenerated.

**Provenance stops naming the machine and starts naming what an id promises.**
- `host` is optional and deprecated: a VPN hostname reached a durable, synced record
  (tcat-tool-standard#17). `site` (which store wrote it) and `arch` (the CPU architecture, from
  `platform.machine()`) replace it. Neither is hashed; the same computation on two architectures
  mints one id, which is what makes a store shareable.
- `determinism`: `deterministic` (the default when absent: one id, one set of bytes; a collision
  with different bytes is a defect and a collection refuses it) or `stochastic` (one id, one
  COMPUTATION, several realizations told apart by `content_sha256`; kept side by side, and a
  cache hit returns one). One joint fit was minted under a single id on two
  architectures with different parameters (tcat-tool-standard#22). The architecture never enters
  the id; this field carries the difference instead.
- `content_sha256`: the payload's digest, excluding the record itself, computed at commit.
- `tool.package_digest`: the tool's own digest, the one its `.tcat-fingerprint.json` indexes.
  `source_digest` is a combination the index never sees, so a record could not be traced to a
  commit (tcat-tool-standard#16); now it is two lookups, this digest and `libraries[].digest`.

**Also:**
- `campaign.artifacts[].kind` accepts `uncertainty-ensemble`, the tool declarations' name for
  what this field called `ensemble` (#12).
- `base_conditions` gains shared names for electrochemistry (electrolyte, pH, solvent,
  electrode_area_cm2, reference_electrode); it was already open to any field (#13).
- Field descriptions no longer presume catalysis (`sample_id`, `catalyst_family`,
  `reaction_system`, `autonomy_level`, `measurement_type`); the skeleton's example documents
  declare the current schema (#13).
- The validator names the field and the pattern when a `provenance.artifact_id` (inline or by
  reference) does not match `<tool>-<name>-YYYY-MM-DD-<hash>`, and points at
  `tcat_data.ids.make_artifact_id`; the raw oneOf error named neither (#11).

## Standards 0.11.0 (package 0.10.0) — 2026-10-08 · schema 0.8.0

Approved by the PI 2026-10-08 (COLLABORATION.md section 5). Package 0.10.0. `0.7.0` frozen
with a checksum manifest and added to the retention test; examples and fixtures regenerated.

**A protocol may be `custom`, and `base_conditions.pressure_kPa` is optional**, so experiments
outside gas-phase catalysis (potential steps and sweeps, impedance, cooling profiles, dosing)
are recorded honestly instead of by mislabelling. A custom protocol names itself, describes
itself, and lists the quantities it drives (`parameters.inputs`), each with units and either the
dataset channel recording the executed input or a programmed `schedule` of hold/ramp segments.
The validator names the input missing both, and an input channel absent from the dataset's
`channels`. Additive: no 0.7.0 record changes meaning.

**Also in package 0.10.0 (tooling):**

**`tcat-spoke init` for a tool of one's own** (found by an outside-user walkthrough):
- A tool spoke asks which HUB tool it implements. Left blank (the default), the tool is the
  spoke's own:
  - its command is `tcat-<name>`, with no doubled `tcat_tcat_` package;
  - the skeleton's `declarations/<command>.tool.json` becomes its local declaration;
  - tests and CI check it with `tcat-conform --declaration`.
- `--answers` fills `kind` and `standard_version` from `--kind` (and accepts `tool`). The keys
  are listed in `init --help`.
- A data spoke's `.standard-version` is pinned to the installed standard.
- Placeholders are filled in `.py` files, and `[SPOKE NAME]` / `[LAB OR CAMPAIGN NAME]` are
  filled.

**`tcat-spoke init --owner <account>`** (also `owner` in `--answers`; the interactive
prompt asks, default `TransientCatalysis`). A spoke or campaign may live in someone's own
GitHub account: its url, its CITATION title, and -- outside the org -- its copyright line
become the owner's, while every link to the standards still points at the org. The owner is
init-only and never written to a manifest (the git remote records it). An outside repository
is told at the end of init that CI needs a repository secret `TCAT_HUB_TOKEN`. No schema
change; `tcat_data` is outside every tool identity (`import_closure` ignores it), so no
artifact id moves.

## Standards 0.10.0 (package 0.9.0) — 2026-10-05 · schema 0.7.0

Approved by the PI 2026-10-05 (COLLABORATION.md section 5). Package 0.9.0. `0.6.0` frozen
with a checksum manifest and added to the retention test; examples and fixtures regenerated.

**A campaign may be frozen.** `campaign.freeze` (`date`, `reason`, `environment`, optional
`by`). Present means the campaign is checked against its own pins -- installed from the
environment lock it names, written at freeze time -- and never against the toolchain's main,
so tools can move on without making a finished study stale. A frozen campaign must be
`complete` or `abandoned`. Absent, nothing changes meaning.

**A campaign may hold notebooks.** `campaign.held`: each entry names a committed notebook,
why and when it is held, and the tool identities it ran on. Inside a campaign that otherwise
tracks main, a held notebook is checked against its own identities rather than the pins, so
an expensive exhibit is not re-executed on every tool change -- and it must still have run on
exactly those identities, so a hold never hides a notebook that ran on something else.

## Standards 0.9.0 (package 0.8.0) — 2026-09-28 · schema 0.6.0

**Quasi-steady species (2026-09-29, additive within the unreleased 0.6.0).**
`mechanism.quasi_steady`: species whose coverage has gone to zero in a limit of a parent
mechanism -- every rate term carrying theta_X^p has had its constant taken to infinity as
lambda^p while theta_X ~ 1/lambda, so the SCALED coverage w_X = lambda theta_X is an
algebraic unknown fixed by X's own balance. For the vacancy `*` this is the saturated
surface: the remaining coverages sum to one and the site balance is the algebraic row. One
`reference` term per species carries no constant (w_X is in its units) and every other
scaled term's constant is k / k_ref^p. Motivated by a CO-oxidation mechanism reduction whose
remaining flat directions were exactly these limits (one on the vacancy, one on O*). The free-parameter-count advisory counts reference terms out.

**A step may declare a structured rate law: a numerator vacancy exponent and a rational
denominator with named constants.** `rate_law.site_exponent` (optional, integer, possibly
negative) and `rate_law.denominator` (`constant_term` + terms, each a named FREE constant
times a product of coverage / vacancy factors). The denominator form is the Briggs-Haldane
quasi-steady-state lump: `CO* + O* -> CO2 + 2 *` with rate k4 theta_CO theta_O / (1 + Q4a
theta_*), Q4a = k_4/k5, obtained by imposing d theta_CO2*/dt = 0 in the parent and taking
the fast-intermediate limit at fixed ratio -- bounded below by one, so numerically ordinary
where the equilibrium lump (site_exponent -1, its Q -> inf corner) is singular. `site_exponent` It exists for one reason: a step LUMPED through a
quasi-equilibrated intermediate. With `CO* + O* <=> CO2* + *` at equilibrium and
`CO2* -> CO2 + *` slow, the intermediate's coverage is K theta_CO theta_O / theta_* and the
CO2 rate is k K theta_CO theta_O / theta_*; the limit K -> 0, k -> inf at fixed product
removes CO2* and leaves one step, `CO* + O* -> CO2 + 2 *`, whose forward rate divides by the
vacancy -- the site the equilibrium released before the slow step. The equation's mass
action would read theta_*^0 there, so the grammar alone could not carry the limit that a
fit's flat direction (K4 and k5 loaded with opposite signs: the data sees only their
product) asks for. Recorded on the step because it changes what the step's constant MEANS.

Absent, the rate law is the equation's mass action; no existing record changes meaning.
Hashed into a specification's id like every science block (`tcat-spec`'s deny-list of prose
is unchanged). `0.5.0` is frozen with a checksum manifest and retained.

Two additions for thermodynamically consistent reduction, same day: a closure constraint may be
`equilibrated: true` (the step carries no constant, its K is derived, its rate is a multiplier --
the consistent form of 'this step is fast'), and a denominator term may be `derived` from two
named slots (ratio or product) rather than free, so a Briggs-Haldane Q built on a closed reverse
stays closed. There is deliberately no way to declare a step irreversible AS A REDUCTION: k_-i -> 0
breaks the cycle constraint; `reversible: false` stays a hypothesis a human writes.

**Approved by the PI as a standards bump on 2026-09-30 (COLLABORATION.md
section 5)**, together with `thermodynamics.reverse_barriers` and `steps[].modified`.

## Standards 0.8.0 (package 0.7.0) — 2026-09-18 · schema 0.5.0

**A fourth location form, `uri`, and the exactly-one rule stops being quadratic.**

A manifest entry could point at a repository path, a plain URL, or a git-LFS object.
None of those describes bytes held by a service where retrieval is a negotiation rather
than a GET -- which is what the project's data platform is, and what a facility archive
or an object store would be. `uri` is a scheme-tagged string; the SCHEME selects a
resolver, so a second host arrives by registering a resolver rather than by minting a
schema version again.

`http` and `https` are deliberately refused in `uri`: those are `url`, and one address
expressible in two fields is the ambiguity the exactly-one rule exists to prevent.

An authority with no dot in it is a deployment ALIAS, resolved at fetch time. That is
what lets a locator committed to git survive a host migration -- the platform this was
written against carries its environment inside its identifiers, so a literal hostname in
a manifest would have to be rewritten across every record at a production cutover.

The cardinality rule is now `oneOf` over four `required` clauses rather than `anyOf`
plus one `not` per pair. The old form needed three not-clauses for three forms and would
have needed six for four and ten for five -- quadratic in the number of location forms,
which is precisely the thing this field exists to stop being expensive. `oneOf` says
both halves at once: zero locations points at nothing, two leaves a consumer unable to
tell which is authoritative. Its error text is poor, and `validate.py` already pays that
cost for this rule with a readable message.

**The durability advisory now names the EXEMPTION.** It warned about `url` by name, so
`uri` -- and anything added later -- would have escaped it silently. It now exempts
`path` and `lfs_oid`, because those are as durable as the repository itself, and warns
about everything else. Same asymmetry as the protocol rule in 0.4.0 and the spec hash:
the thing that gets away with something is the thing that has to be named.

No existing record changes meaning. `0.4.0` is frozen with a checksum manifest and
retained, as `0.3.0`, `0.2.0` and `0.1.0` are.

## Standards 0.7.0 (package 0.7.0) — 2026-09-09 · schema 0.4.0

**`measurement_type` is a free string, and an unanticipated modality is presumed experimental.**

Through schema 0.3.0 it was an enum of eight, so a `raman`, `drifts` or `tpd` dataset could not
validate — refused for its NAME, while `channel.quantity`, what the instrument actually measures,
was already free and `surface_coverage` validated unchanged. The standard should not decide which
experiments exist. An unknown value now validates and draws an advisory nudge toward the shared
vocabulary (`KNOWN_MEASUREMENT_TYPES`), never an error.

The protocol rule inverts with it: it now reads "not `characterization` or `computational`", so a
modality nobody anticipated inherits the requirement to declare a protocol instead of escaping it
silently. The exemption is the thing that must be named — the same asymmetry the spec hash uses.
No existing record changes meaning: all eight previous values behave exactly as before.

`0.3.0` is frozen with a checksum manifest and retained, as `0.2.0` and `0.1.0` are.

## 0.6.1 — 2026-09-09

**The package version and the standards version are separate numbers.** `__version__` (with
`pyproject.toml` and `CITATION.cff`) describes this distribution and moves freely;
`STANDARDS_VERSION` (with STANDARD.md's two statements of itself) describes the rulebook and
moves only on a normative change, which `COLLABORATION.md` section 5 reserves for written
approval. The schema version stays a third number, as it already was.

Why: one number served both, so every tooling release spent a standards version — three did on
2026-09-09 alone (the package rename, the text-normalised digest, the scaffolds), which made
"a standards bump needs approval" either a formality or a blocker. The two start equal at 0.6.0
and diverge from here; those three bumps are not re-litigated. This release is itself the
demonstration: package 0.6.0 → 0.6.1, standards unchanged at 0.6.0.

**The package version and the schema version are different numbers and move
independently.** This file used to say they moved together; they did not, and
the claim is what let four files drift to three different answers. Today the
package is 0.3.0 and the schema directory is 0.2.0.
`test_the_package_version_matches_the_standard_document` now parses all four
places, so the drift cannot come back.

## 0.6.0 — 2026-09-09

**`tcat-spoke init --kind data|tool|campaign <new-dir>`** materialises a repository skeleton from the installed standard that defines that kind, then fills it in as before. The skeletons ship as package data (`tcat_data.scaffold`; the tool and campaign ones inside their own standards) and the three GitHub template repositories are retired: a skeleton kept apart from its standard drifts, one shipped inside it cannot.

## 0.5.1 — 2026-09-09

**The identity digest is interpreter-independent.** `normalised_source_digest` hashed an `ast.dump`, which differs between Python 3.11 and 3.12 — the same source gave two digests, i.e. two identities for one tool. It now hashes normalised text (`normalised_source_text`: docstrings out by AST position, comments out by token, trailing whitespace and blank lines dropped), identical on both. Every digest moves once; reformatting whitespace now moves one too.

## 0.5.0 — 2026-09-09

**Package renamed `tcat_standard` → `tcat_data`.** `import tcat_data`; console scripts (`tcat-validate`, `tcat-spoke`) and the distribution name `tcat-data-standard` are unchanged. Schema stays 0.3.0. The reason is the org's naming: three standards, one per kind of thing that has one — `tcat-data-standard` / `tcat_data`, `tcat-tool-standard` / `tcat_tool` (was `tcat-analysis` / `tcat_analysis`), and a `tcat-campaign-standard` to come. See `tcat-tool-standard/ARCHITECTURE.md`.

## 0.3.0 — 2026-09-01

Accepted by the team, and the first release written against real data rather than
in anticipation of it. Schema **0.2.0 is minted and 0.1.0 is frozen**.

**`maturity`** — how much weight someone else may put on a record. Four ordered
rungs (`sandbox`, `working`, `reviewed`, `published`) plus the terminal
`superseded`, every one with an entry criterion a validator can check. Absence
means `sandbox`, so nothing already written changes meaning. `warnings_accepted`
makes a `working` claim falsifiable, and is the only place an advisory check
gains a consequence -- attached to a voluntary claim, never to CI. STANDARD.md 15
carries the table separating it from the four state fields that already exist,
because a fifth vocabulary that overlapped them would have been worse than none.

**`reviewed` is where a human becomes answerable.** Below it a record may be
entirely agent-generated with nobody claiming it is right -- which is a
legitimate state the lower rungs exist to describe honestly. At and above it, a
named steward is claiming it. That is the whole reason the ladder has this shape,
and STANDARD.md 15 now says it in one sentence.

The criterion is ACCOUNTABILITY, not independence: the reviewer should be one of
the record's own stewards, and a sole steward vetting their own work is the
intended case rather than a suspicious one. An earlier draft required "at least
one project PI" and warned about self-review -- the first is unverifiable (the
standard has no roster, and one document cannot know one) and the second warned
about the normal case, which is how people learn to skip warnings.

**The rungs carry plain-language definitions**, and `internally_reviewed` is now
just `reviewed` -- "internally" was doing no work once `published` covered the
external case. Two changes came out of scrutinising the definitions rather than
transcribing them.

`superseded` no longer requires `superseded_by`. The definition covers
ABANDONMENT as well as replacement, and abandoned work has no successor to point
at; requiring one would force people to invent a replacement or to leave a record
at a rung that overstates it. `superseded_reason` is required instead -- it is
what distinguishes the two cases -- and a missing successor is a warning.

`superseded` does NOT mean deleted, and STANDARD.md now says so in terms.
Superseded work leaves public and shared exports and must never be a dependency,
but the artifacts stay: their ids are how published results are traced, so
deleting them breaks the provenance of work that cited them, and a deleted failed
run cannot be counted in an exclusion table. That is PROMOTION.md's deprecation
rule, TRACE-AI A5, and the registry's append-only rule, all saying the same thing.

Also stated: the rungs do not set access (`access_status` does, and neither is
derivable from the other), and they are NOT monotone -- a review that finds real
problems moves a record from `reviewed` back to `working`, which is the system
working.

**`stewards`** — who is answerable now, required on the spoke manifest, with a
closed duty enum and CRediT contributor roles. `.github/CODEOWNERS` is generated
from it so metadata and permission cannot drift. `personnel` stays alongside:
who did the work and who answers for it now are different questions, and merging
them would either hand every past contributor write access or lose the history
when somebody graduates. The manifest also gains `spoke_id` and `kind`, and loses
`contacts` -- which had zero instances anywhere, and which 0.1.0 still accepts.

**Fixed.** A spoke's `standard_version` was applied as an override that beat each
document's own `schema_version`. No spoke had a manifest yet, so nothing was
mis-validated; it would have bitten on the first one, revalidating every existing
document against a schema they were never written against and reporting it as
though the schema change had broken the data. It is now a fallback, and the
precedence is documented on `validate()`. `_infer_kind` also learned about spoke
manifests, which it had been skipping in silence.

**0.1.0 is frozen**, with a checked-in checksum manifest and a test, because
prose did not stop it being amended four times -- twice after real data already
declared it. See STANDARD.md 6, which now records that honestly in the past
tense.

The three dated sections below were amendments to 0.1.0 made while this work was
on a branch. They ship here, unedited, because what they say is accurate.

### 2026-08-29 — uncertainty stops being conditional by accident

Uncertainty stops being conditional by accident (branch `axial-reworked`). All additive and optional on 0.1.0, each
field's ABSENCE stated to mean exactly what every existing document meant —
**no existing document changes meaning, and no existing artifact id changes**
(the additions are all optional properties; nothing regenerates an existing
example's bytes except the new example files themselves).

- **`conditioning` block on `uncertainty-ensemble`** — `kind`
  (`conditional`/`marginalized`/`profiled`), `held_fixed`, `marginalized`,
  `prior_source`, in GUM's vocabulary (Type A / Type B / combined standard
  uncertainty, JCGM 100:2008). Absence = `conditional`, the silent
  pre-existing meaning, now readable. Plus `parameter_roles` (absence = all
  `interest`), `nuisance_budget` (the ranked ask list; `sigma_nuisance` is
  nullable ON PURPOSE — an unstated Type B routes to the prior-free envelope,
  never an invented number), `components` (mixtures over competing
  structures), and `approximation` (quadratic vs profiled vs sampled —
  orthogonal to `method_family`, which erases exactly that distinction).
- **Calibration sigmas grow to the whole chain**: `reference_pressure_sigma`
  in `pressure_normalization`, `slope_sigma`/`intercept_sigma` in `baseline`,
  a `matrix_sigma` map parallel to `matrix` (the `declared_unused` shape), and
  a record-sourced `priors` map (PEtab's priorDistribution vocabulary) for
  coefficients whose record carries disagreeing values.
- **`bed.uncertainty` on the protocol** — a map keyed by sibling field names
  (promotion to `{value, sigma}` would break every existing record); a key
  naming no sibling is a structural ERROR, same rule as channel references.
- First `uncertainty-ensemble` example (`examples/uncertainty-ensemble-example.json`
  + its seeded samples CSV), with the conditioning block filled in as a model
  of saying-out-loud.
- Advisory checks: `parameter_roles` length, marginalized-with-no-names,
  mixture weights summing to one, mixtures declaring a sampled family.

### 2026-08-27 — the reactor model becomes part of the hypothesis

The reactor model. Forced by the reproduction target: the reference CO-oxidation fit
to be reproduced within its stated uncertainty (Penn State's MATLAB reactor model) is a
one-dimensional axially-dispersed packed bed, and every `model-spec`
written against this schema so far describes what reacts and is silent about where.
A rate constant is not portable between a bed and a point, so with the reactor
unstated the reproduction could not be evaluated — a disagreement would be
unattributable between the fit and the reactor. Both blocks below are additive and
optional; **no existing document changes meaning, and no existing artifact id
changes** (checked: the three shipped model-spec examples hash identically before
and after).

- **`reactor` block on `model-spec`.** Optional. Its absence is the gradientless
  treatment — catalyst sees one gas composition, gas is an input rather than a
  state, observable is a per-site rate times a fitted scale — which is what a spec
  without it has always meant. With `kind: axially-dispersed-packed-bed` the gas
  becomes a state with an axial coordinate and the observable becomes the outlet
  composition. Carries the discretisation (`nodes`, `convection`, `outlet`,
  `velocity`), the correlation-set tag it was fitted against, and how the unlogged
  inlet is reconstructed.

  It lives in the *specification* rather than in a capability registry for the
  reason `thermodynamics` does: the treatment is a property of the hypothesis, not
  of the fitting code, so it must be hashed through input 0. And a registry entry is
  a bare name — it could not carry the node count or the stencil, and a hashed name
  beside unhashed numbers is the failure `CONTRACT.md` §2 calls the worst one
  available.

- **`bed` block on the protocol's `base_conditions`.** Packed length, diameter, void
  fraction, effective particle diameter, diluent and densities, site density. This
  is measured geometry and belongs to the experiment, not to the model — but a
  reactor model cannot run without it, and for the CO-oxidation campaigns **it
  existed nowhere in any record**: the numbers lived only inside the reference MATLAB
  drivers. `bed_volume_cm3` already existed and was used by no record;
  it is kept, and length and diameter are preferable because they also fix the
  velocity.

  The `void_fraction` description says to compute it from the loaded masses rather
  than quote a handbook figure, which is not pedantry: the reference driver carries
  a commented-out literal from an undiluted bed above the line that computes
  the value for the diluted one, and taking the literal would put the gas holdup
  far out.

- **`rate_basis` on the `reactor` block** (2026-08-28). What one unit of rate
  means, and therefore the units of every constant: `per-catalyst-mass` (the
  reference implementation's mol/(kg s), the default) or `per-site` (turnover
  frequencies, with the bed's measured site density moved into the gas-coupling
  factor). Added because the axial spec family needs both: the reference-comparison
  variant must carry the reference implementation's units so "within stated uncertainty" is checkable
  constant by constant, while the notebook-comparison variants must carry the
  gradientless treatment's units so the reactor comparison is a subtraction.
  The two are the same physics related by exact scalars, and a regression test
  holds the integrated fields identical under the conversion.

Both are DRAFT on branch `axial-PDE`, for the team to accept or
overrule. What the implementation measured supports both: the axial CO\* gradient
across the bed at the peak of a pulse is a substantial fraction of a monolayer, and
modelling the velocity as constant leaves the outlet oxygen response wrong by an
order of magnitude more than modelling it as variable does.

### 2026-08-24 — the first real dataset, and what it forced

First contact with real data. Every change below was forced by a specific thing
in the first CO-oxidation PRBS export or in J. Kitchin's reference fit of it; none was designed in
the abstract. Schema `0.1.0` is amended in place rather than forked, per
`STANDARD.md` §6 — nothing has been tagged and no data was written against it.
That window closes at the first tagged release, which is why these are being
made now and circulated for the team to overrule.

- **PRBS `waveform` replaces the flat LFSR fields.** Three forms — `lfsr`,
  `recorded`, `reconstructed` — discriminated by `form`. The real experiment is a
  randomised-dwell binary train with no LFSR anywhere, and its
  valve schedule was never logged. The old required set could not describe it
  truthfully. `parameters.label` is added for the operator's own sequence name,
  explicitly untrusted: in the export at hand the identical label appears on every
  run, at different temperatures.
- **Per-channel time bases.** A channel may name its own `time_column`, and
  `time_base.kind` may be `per_channel`. A scanning quadrupole visits its masses
  in sequence, tens of milliseconds apart, so each species is
  timestamped at its own acquisition instant. One shared time column would
  misdate every species but the first.
- **`t0` is no longer required**, but its absence must be explained via
  `t0_absent_reason` (advisory). The export carries elapsed milliseconds only. A
  fabricated wall-clock is worse than a stated absence: it silently licenses a
  cross-modality alignment that was never measured.
- **`corrections_applied` on a dataset.** Records transformations already baked
  into the numbers — the workbook's fraction sheets have the MS fragmentation
  split applied already. Unrecorded, that is unrecoverable in both directions.
- **`ms_fragmentation` calibrations** may carry the cracking pattern inline as a
  `matrix`. An entry now needs either `channels` or `matrix`. An `ms_sensitivity`
  calibration that cites no fragmentation matrix and never mentions why is warned
  about.
- **`sample.properties[].reference`** for values taken from an external
  publication or SI rather than measured under this award.
- **`provenance.tool.conforming`.** The tool name had to match `tcat-<verb>`,
  which no artifact predating a conforming tool can satisfy — and the first real
  canonical data was converted by a lab script, as every spoke's first data will
  be. Setting `conforming: false` permits any name; leaving it unset still
  demands a `tcat-` one, so the flag cannot be used to duck the naming rule while
  keeping its guarantees. Recorded as a queryable field rather than waived in a
  notes string, because "what here was never produced by a conforming tool?" is a
  question release review has to be able to ask.
- Validator: waveform violations name the missing field rather than emitting
  `oneOf`'s "not valid under any of the given schemas".

### `model-spec`: a mechanism is an artifact, not a registry name

A new document kind, and the one change here that is a re-think rather than a
correction.

A specific mechanism had been named in the analysis hub's `models` capability
registry, where adding a name costs a pull request and changing its meaning is
breaking. That is right for a **method** vocabulary -- `laplace`,
`hold_constant`, `d-optimal` -- which is small, stable, and shared. It is wrong
for **mechanisms**: they are combinatorially many, they are generated
automatically by discovery and reduction, and comparing competing ones is the
science rather than a maintenance event. A registry entry per candidate puts a
pull request in front of every hypothesis.

The standard had already made this exact call once, for calibrations: "a
first-class, versioned, content-addressed artifact -- not metadata attached to a
dataset". A mechanism is the same shape of thing -- revised independently,
depended on by many results, and its revision has to be able to say what went
stale. So it is an artifact too, and content addressing supplies what the
registry was protecting: two specifications differing anywhere hash differently,
so they cannot collide, and nobody has to coordinate to guarantee it.

- `model-spec.schema.json` covers a mechanism (`family: microkinetic`), a
  network architecture (`neural_ode`, `rnn`) or a term library
  (`sparse_regression`) -- so a neural baseline is described the same way,
  its seed included.
- Each step declares `reversible` explicitly, required rather than defaulted: an
  unstated reversibility is the difference between an eight- and a
  ten-parameter fit, and a default would silently pick one. A `constraint` block
  records a reverse constant fixed by thermodynamic closure instead of fitted.
- `free_parameters` declares the packing order and bounds, because those belong
  to the hypothesis -- two implementations using different ones are not
  producing comparable fits. An advisory warns when the count disagrees with
  what the steps imply.
- Two examples ship deliberately as a PAIR: the same five-step CO oxidation
  network with steps 4 and 5 irreversible, and with them reversible under a
  thermodynamic closure. Eight free constants against nine. They exist to make
  mechanism comparison demonstrable rather than assertable.
- Distinct from `model`, which is a FITTED model -- trained parameters, training
  data, metrics. This is the hypothesis before any of that exists.

## 0.2.0 — 2026-08-20

Second pass, driven by a clause-by-clause audit against the project Data
Management and Sharing Plan.

### Three new document kinds

- **`sample`** — a physical catalyst. Synthesis method, precursors with lot
  numbers, ordered thermal treatments, nominal *and* measured composition, and
  independently measured properties each with a method and uncertainty. One
  sample is measured many times across three institutions; repeating its history
  on every dataset guarantees the copies diverge. The `properties` object is the
  side of the join (a rate constant against a measured catalyst property) that
  is easy to leave in a notebook until too late.
- **`model`** — a fitted or trained model as a research product. One schema for
  both ends of the graded palette, because two would put an arbitrary line down
  the middle of a palette whose point is that the boundary moves per question.
  Splits are expressed as **groups**, not rows, so leakage is checkable rather
  than asserted. Metrics declare their split and warn without an interval.
  `limitations` is warned about when empty.
- **`publication`** — a manuscript and its full dependency set, with the role
  each artifact plays. Traceability runs from the paper outward; reconstructing it
  at submission means walking every artifact asking whether a figure used it.
  `data_availability_statement` becomes required at `accepted`.

### Fields

Added, all optional: `project`, `objective`, `software` on `dataset`, `sample`,
and `model`; `chemical_identifiers` (formula, InChI, InChIKey, SMILES, CAS,
PubChem, COD/ICSD, Materials Project) on channels and samples. These are the last
of the DMSP's enumerated metadata list. Optional rather than required because
none is lost by being backfilled — a funding award can be added later from records
that already exist, whereas a deleted failed run cannot.

Added `split_assignment` to the shared definitions: TRACE-AI B2 made structural.

### TRACE-AI

Four Model Development items moved from "assembled at write-up" to "recorded as
you go" — B1, B2, B3, and B5 now have homes in the `model` document. B4 stays at
manuscript time: it is an argument, not a field, and a schema demanding one would
get "see manuscript". `profiles/trace-ai/enforcement.md` and `crosswalk.md`
updated; the pin is unchanged at v2.2.0.

### On amending 0.1.0 in place

Schema `0.1.0` was amended rather than forked to a new directory. It is a
pre-release draft that nobody has used, and manufacturing a fake version history
before either version had a consumer would be worse than saying so plainly.
`STANDARD.md` §6 now states that retention begins at the **first tagged release**.

### Fixed during development

- The new advisory checks were initially inserted into `_structural_errors` as
  well as `_advisory_checks`, because the anchor string appeared in both — so an
  empty `limitations` field failed validation instead of warning. Caught by the
  errors-versus-warnings tests, which is what they are for.
- `test_every_documented_field_has_a_description` caught twelve undescribed
  fields across the three new schemas. It has now caught real omissions on both
  passes.

## 0.1.0 — 2026-08-20

Initial draft, for team review **before any real instrument data exists**. That
timing is deliberate: the required-field set is the one thing here that is
genuinely expensive to change later, so it should be argued about now.

### Schema (0.1.0)

Six document kinds: `dataset`, `manifest-entry`, `calibration`, `provenance`,
`uncertainty-ensemble`, `protocol`, plus shared `defs/common`.

Decisions worth flagging for reviewers:

- **Required fields** are the infrastructure spec's §3.1 list plus the fields the
  project DMSP commits to that would be unrecoverable if retrofitted:
  `sample_id`, `measurement_type`, `access_status`, `license`, `protocol` (for
  experimental modalities), and `layer`. `personnel`, `funding`, `publication`,
  `reaction_system`, `catalyst_family`, and `notes` are defined but optional, so
  the field names are stable when they are promoted.
- **Units and uncertainty are per channel**, not two parallel top-level maps. Two
  maps can drift apart — a channel in one and not the other — and that drift is
  the exact failure the rule exists to prevent.
- **The artifact hash rule is normative and lives here**, not in the analysis hub.
  Content addressing is only site-independent if the canonicalisation rule is
  shared; otherwise the same computation yields different ids at different
  institutions and the cross-site cache silently stops hitting.
- **PRBS protocols require `register_length`, `taps`, and `seed`**, so a waveform
  is regenerable from metadata rather than inferred back out of the trace.
- **Calibrations are time-indexed even with one entry.** A fixed calibration is
  the degenerate case of a drifting one.
- **`extensions` is ignored, not rejected**; unknown top-level fields are
  rejected. Promotion threshold: the same field in three labs' extensions.

### Validator

`tcat-validate` with per-kind and tree-walking modes, JSON output for tooling,
and errors that name the offending field. Warnings are advisory and never affect
exit status.

### TRACE-AI profile

Pinned at **v2.2.0** (`961c9a9`, 2026-06-12), not v2.0.0.

- v2.0.0 predates the accepted manuscript, and v2.1.0 revised item wording across
  A1–D3, so v2.0.0's item text is superseded.
- For the record: the infrastructure spec gave v2.0.0's commit as `5d11e14`,
  which is not that tag — v2.0.0 is `5101e24`.
- The spec also described the autonomy scale as A0–A4. It is **A0–A5**, per
  upstream's own `autonomy-run-log-template.md`. The schema enum reflects this.
- Cite the published paper (*Chem Catalysis*, DOI `10.1016/j.checat.2026.101755`),
  not the ChemRxiv preprint.

### Known gaps

- All three converters (`ms-csv`, `ir-spectra`, `xas`) are stubs. Interfaces are
  fixed; bodies wait for real instrument files. A converter written against a
  guessed file layout is worse than none, because it looks finished.
- Nothing here has been exercised against real data. The synthetic example exists
  so every required field has a worked, checkable value — its checksum is the
  real checksum of `examples/data/prbs-co-ox-synthetic.csv` — but a synthetic
  trace cannot surface the fields real acquisition turns out to need.
- Open questions are tracked in STANDARD.md §13, including AmSC/ModCon
  interoperability and cross-instrument clock alignment.
