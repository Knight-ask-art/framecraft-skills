# Unified Visual Light–Color Knowledge System 0.8.7

This is the native catalog. No older catalog runtime or approval migration. The migration audit is a development record only. The graph and independent Handoff 2.0 wire contract are the current structural interfaces.

## Layout and meaning

`assets/visual-knowledge/entries/` contains seven JSONL domains. `taxonomy.json` describes their facets. `schemas/` defines entry/source/recipe/selection shape. The unified core has conditional material, filter and medium profiles rather than unused material fields in all domains. `sources/registry.json` records title, locator, publication/access/verification dates separately, source class, version and rights status; entry-level `source_refs` state claim scope and distinguish authored design from source-informed mechanism. A report-based source is not directly reverified by this release; paraphrased visual relationships are not reproductions or claims of certification. `terminology/aliases.json` is a deterministic index, not a material recognition model. `recipes/combinations.jsonl` contains candidate combinations, not automatically activated looks. `professional-revision.json` records a per-ID revision and old/new basis digests for all 263 entries. `migration-audit.json` is historical only; do not load old definitions in parallel.

Observable/basis/intent text describes conditional, potentially visible relationships; only the task binding and actual image observation establishes what is present. Treat source-level physics, professional practice and authored design rules differently. Sources may be public summaries or public technical documents; do not infer that access means permission to redistribute, that an original standard has been implemented, or that an image's material constants or color pipeline can be measured from one RGB result. No proprietary LUT file, exact lens or film emulation is provided.

Substrate identities reference reusable mechanisms; finish/state entries require confirmed substrates and same-region eligibility. Searchable variants (e.g. brushed steel) carry canonical substrate plus implicit state. Do not select variant plus duplicate state or incompatible finish. Mechanism entries explain behavior rather than assert new object properties. Appearance families, hue directions and local relations are separate. Mixed light is source coverage plus local appearance, not a default teal-orange palette. Medium means participating atmosphere, not surface wetness. Perception and transfer are review-only. Optical filters may be review-only or explicitly authorized appearance simulation; digital post has its own stage and permission. ND does not mean darken the image; CPL depends on dielectric interface and geometry, not all reflection; diffusion and halation differ from digital bloom. A model may only approximate visible effects, never claim physical filter capture unless actual capture is documented.

## Query

Run from skill root. Python 3; jsonschema for full schema validation/test, Pillow/NumPy for optional image tools. The engine verifies the small catalog locally, filters by context and ranks aliases. Return a short list to the conversation; read selected entries only. Do not paste the full catalog into a model request.

```sh
python scripts/knowledge_base.py validate-catalog
python scripts/knowledge_base.py search "mist" --domain filter --stage capture --medium photo --summary
python scripts/knowledge_base.py search "warm" --summary
python scripts/knowledge_base.py search "glow" --slot digital-post --summary
python scripts/knowledge_base.py search "brushed steel" --domain material --summary
python scripts/knowledge_base.py search "soft source" --domain light --path generate --dimension light_field --summary
python scripts/knowledge_base.py get material.variant.brushed-steel light.relation.large-soft-source
```

Use `--slot`, `--facet`, `--family`, `--use`, `--path`, `--stage`, `--dimension` (repeatable), `--medium`, `--limit`. Search returns candidates; an exact multi-domain alias remains ambiguous unless context resolves it. `recipe ID` returns constituents and optional items for manual binding; it never expands or executes them. No inferred object or lighting property becomes a design instruction through search.

## Select, resolve, approve

For a current graph containing `porcelain` and `window`, author a selection (the agent writes this; no user form):

```json
{
  "version":"0.8.7",
  "task_id":"CURRENT_TASK_ID",
  "color_policy":"authorized_color",
  "facts":[{ "predicate":"apparent-source-extent", "entries":["light.relation.large-soft-source"], "regions":["porcelain"], "sources":["window"], "evidence":"designed", "note":"Broad nearby window explicitly planned for this receiver.", "extent":"large" }],
  "reference_evidence":[],
  "effect_authorizations":[],
  "bindings":[
    {"entry":"light.relation.large-soft-source","regions":["porcelain"],"sources":["window"],"dimensions":["light_field"],"evidence":"designed","use":"design","priority":"required","reason":"User authorizes broad soft window illumination; receiving region and source already in target graph."},
    {"entry":"material.identity.porcelain","regions":["porcelain"],"sources":["window"],"dimensions":["value"],"evidence":"designed","use":"design","priority":"preferred","reason":"The target object is specified porcelain; preserve its receiving area and material."}
  ]
}
```

Use actual task ID and existing graph IDs, not placeholders. Evidence is `observed`, `designed`, `inferred`, `unknown`. Designed means authorized current target, not an uncertain observation. Inference/unknown can be reviewed but not injected. Review-only has no dimensions and preferred priority. `color_policy`: `authorized_color`, `achromatic`, `inherit`; the latter two do not grant new color changes. Graph locks and task path always limit dimensions. Explicit `simulation` is not physical capture; output permission required. Graph's own sources, coverage, actual substrate and appropriate medium are checked. State and effect conditions are conditional human/agent-reviewed obligations as well as machine checks; code cannot determine whether an image actually has the stated material or field. Preserve nonphotographic value/mark mapping, not forced photographic optics. No automatic addition of lights, objects, weather, patina, color, material, filters or surface states. Review-only knowledge may inform analysis, not an executable clause.

### Professional conditions and evidence

A catalog entry has a `knowledge_role` (causal rule, relation, dimension, identity/state/variant, look family, explanation or diagnostic). Hue directions are dimensions, not universal looks; optical mechanisms and perception/transfer explanation records do not generate clauses. An entry's `basis`, `observable`, `conditions`, `avoid`, `repair` and source claim scopes are distinct from its executable `clauses`. `verification.structure` refers to data validation, `verification.visual` is `not_performed`; neither is a professional accreditation or per-source independent verification. `source_class`, current binding/fact `evidence`, and validation state are separate axes.

`gates` are required declared facts. For each affected region, use an actual `entries` ID list, `regions`, `sources`, `predicate`, `evidence`, and a short `note`. Only observed or authorized designed facts with compatible scope satisfy a gate; text notes are review evidence, not parsed physical measurements. The engine does not invent facts from aliases, recipe selection or image metadata. If a condition cannot be substantiated, leave it unknown/absent and withhold the effect, or block a required effect. In particular:

| Predicate | Additional fields and rule |
|---|---|
| `apparent-source-extent` | `extent`: small/medium/large; large-soft or small-hard must match actual apparent extent and source scope |
| `source-coverage` | `contributions`: each relevant `(region,source,role)` exactly once; dominant/co-dominant/secondary/trace, one dominant or at least two co-dominant contributors per receiver; no invented overlap; source assignments remain local |
| `transmission-path`, `optical-convergence-path` | `carrier_region`, `path_kind`: reflective/refractive/transmissive as applicable; distinct confirmed carrier with a matching source path and material mechanism |
| `scattering-path` | Actual receiver and source, plus an executable medium dependency at that receiver/source; no automatic fog or beam |
| `medium-extent`, `state-coverage` | `distribution`: localized/layered/continuous/sparse/partial, on the actual authorized region |
| `polarized-interface` | `view_relation`: supportive/unsupported/unknown; confirmed dielectric and supportive geometry only for selective visual simulation |
| Other gates | Confirm the stated receiver relief, occlusion, projected pattern, temporal event, bright feature, image-space boundary, appearance zone, neutral anchor, depth ordering or finish direction as applicable. Review the actual specific geometry in the note and target graph. |

`requires` and `requires_any` refer to executable same-receiver/source obligations, evaluated recursively. Material state also needs a compatible substrate value relation. `links.modulates`, `explains`, `does_not_imply` are typed semantic links used for reasoning, NOT an automatic effect planner. Symmetric `conflicts` and exclusive groups are checked within the appropriate scope. Competing confirmed fact qualifiers do not silently resolve. A fact verifies a declaration's scope and structured qualifiers; it cannot prove a glass object, actual scattering, geometry or physical measurements from scene text. Review semantic consistency, including carrier shape, viewing geometry and permitted attributes, before approval.

For a real reference, optionally record `reference_evidence`: one observation with reference ID, region description, observed feature, zero or more competing hypotheses with evidence and uncertainty, unknowns, and authorized optical attributes. Bind only the source/reference roles relevant to the authorized target; an identity-only image cannot be an optical observation record. Hypotheses remain audit-only and cannot authorize physical parameters or changes. In a new scene, explicitly redesign the target relations rather than transplanting reference content. No single-image claims of measured SPD, IOR, exact film response, or real ACES/ICC processing.

```sh
python scripts/knowledge_base.py resolve graph.json selection.json > proposal.json
```

Review candidates and `requires`, `withheld`, `blocked`, `couplings`, and carrier diagnostics. Resolve same-region incompatible states/look families, conflicting same-source geometry, incorrect source/receiver paths, medium restrictions and permission boundaries. Required withheld relations block. Use `approved_ids` only after checking current target and host semantics. Required candidates and all approved prerequisites must be present; approving a dependent promotes its prerequisites to required handoff obligations. Optional couplings are separate candidates, not automatic requirements. If nothing is applicable keep base graph. Do not overwrite the base graph; never reuse the selection receipt against an altered task.

```json
{"proposal_sha256":"ACTUAL_PROPOSAL_HASH","approved_ids":["ACTUAL_CANDIDATE_ID"],"semantic_review":"reviewed_against_current_user_host_and_graph"}
```

```sh
python scripts/knowledge_base.py apply graph.json selection.json approval.json > reviewed-graph.json
python scripts/render_packet.py export reviewed-graph.json delivery --scene-only
python scripts/model_handoff_v2.py export reviewed-graph.json handoff --scene-only
python scripts/handoff_contract.py validate handoff/handoff.json
```

The approval binds base graph, catalog and canonical selection; edit any of these and resolve again. Output is an enriched graph with native optical relations. Sources, failure cues, conditions and diagnostics remain in audit; model request receives only relevant authorized visual instructions. Handoff 2.0 includes stable relation IDs, source provenance and required dependency edges under `lighting-design.causal-relations`; the independent compiler must preserve the actual obligation mapping, not claims of model capability or actual visual compliance. `reviewed-graph.json` is not an accepted image. Grade-only design returns grade actions; use actual grading tools, not a scene prompt. If target changes, rebase on current graph without prior knowledge-generated relations.

## Maintain and validate

Do not duplicate concepts for every combination. Add a stable domain/facet/ID, role, specific observable/basis, applicable typed gates, scoped semantic links and conditional profiles, bilingual labels and role-specific aliases; use references to mechanisms/states and recipe members. Keep source/claim scope and rights explicit; cite current official sources or label authored design rules. Update alias index, schema/taxonomy if necessary and audit changes. Reject missing IDs, invalid dimensions, dependency cycles, asymmetrical conflicts, incompatible states and unapproved effects. Explicitly review media-specific abstract and color-locked clauses; add positive and negative fixtures. Test current engine plus cooperation/asset scopes. A program check is only program conformance. For visual tests, use real independently recorded requests, shared task and approved reference roles, controlled baseline/ablation, blind host+optical review, and reject degradation relative to same-case best. Candidate recipes remain unvalidated until actual evidence exists. See `validation-v087.md`.

## Reliability rules in 0.8.7

- Bind one coherent source identity per light ID. For concrete emitter types, confirm the target's authored identity; generic lamp/window names do not establish a different source. Use optional `source_identity` and `apparent_extent` fields in the graph, with actual authorized source/receiver scope. Do not use contradictory typed facts to override an existing source or its named extent.
- Bind material identity/variant to the actual region, optionally with `material_id`; confirm `surface_state_ids` or corresponding authored state before applying finish. A review-only or inferred material is not an executable carrier for caustics or CPL. In nonphotographic media distinguish the depicted object from the actual artistic substrate.
- Every active filter effect needs a separate `effect_authorizations` record with the entry ID, affected regions, authorized dimensions (including prerequisite dimensions) and reason. Existing task permission and applicable gate conditions still apply. A monochrome conversion needs an explicitly monochrome target and achromatic policy. Exclusions remain exclusions.
- Interpret explicit negative queries separately from positive candidates. Compound hints (including Chinese phrases) produce candidates for review, not an unrestricted natural-language parser. Disambiguate unresolved semantic slots.
- Preserve each reference role's authorized attributes; a tone reference cannot establish the source light field. Media-specific clauses distinguish lineart, cel, ink, watercolor and general illustration with material-family response; lineart does not automatically acquire color fills.

These checks operate on the authored graph, lexical cues and declared evidence. They cannot independently recognize a material or prove a physically realizable scene. Reconcile ambiguous authoring before approval; do not fabricate a typed field to make a gate pass.
