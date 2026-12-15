# Scene delivery: concise retrieval and scene-only export

Prefer direct design for ordinary tasks. The optional workflow is for complex or previously misrouted tasks. It does not invoke a model or automatically judge visual quality.

## 1. Retrieve relevant knowledge

Use [knowledge-system.md](knowledge-system.md) for native catalog search, selection, resolve and approval. Bind only actual target regions, sources, authorized dimensions and confirmed evidence; use only approved current graph relations. Do not include knowledge records themselves in model inputs.

## 2. Separate the deliverable from its review record

Compile the actual graph and optional session into an inspectable ordered list:

```sh
python scripts/render_packet.py inspect graph.json --session session.json > source-lines.json
python scripts/render_packet.py export graph.json delivery --session session.json --scene-only
```

The exact compiler output is default. Omit `--session` for a standalone design. `--scene-only` is for a task that really asks for one scene, not for intentional graphic layouts, diagrams, posters or multi-panel artwork. The flag only detects a narrow set of obvious development/report tokens in the prompt; it cannot prove a scene is correctly rendered. Do not use a report as a reference image. Analysis/handoff/grade deliverables cannot be exported as image prompts.

`delivery/prompt.txt` is the sole natural-language tool payload; `delivery/audit.json` holds task, graph/session hashes, all source lines, mapping, references and capability check. Do not include audit, source lines, this document, version names, test counts, release images, previous prompts or other tasks in model inputs. The directory must be new. A model requiring actual references/conditions receives only verified current-role assets separately. No tool call is performed by these scripts.

## 3. Optional human/agent-reviewed compression

For a long request, consolidate repetitive clauses with the same target or dependency into natural prose. Maintain explicit scene, medium, content/locks, optical receiver relations, color zones, material response, anchor roles, permitted changes, camera/host and temporal obligations. Never remove a difficult requirement just to reach a character target. Avoid an instruction in every sentence repeating the library or graph name. The review must be based on the current exact compiled source list.

Author `compact.json` with actual values from inspect:

```json
{"source_sha256":"<actual source hash>","graph_sha256":"<actual graph hash>","session_sha256":null,"review":"all_source_clauses_checked_against_current_user_and_host","clauses":[{"source_ids":[1,2],"text":"<single reviewed natural-language clause>"},{"source_ids":[3],"text":"<next clause>"}]}
```

Include every nonblank source line ID exactly once across clauses. The example is schematic; use the actual complete list. Nonempty, single-line clauses are required; a compact request cannot grow beyond the original. Source, graph and session changes invalidate review. The mapping is structural and does not automatically establish semantic equivalence: the coordinator still inspects each clause's meaning. If unable to reconcile, use the exact compiled version or the original simpler task rather than an invalid compact file.

```sh
python scripts/render_packet.py export graph.json compact-delivery --session session.json --compact compact.json --scene-only
python scripts/render_packet.py check graph.json compact-delivery --session session.json --compact compact.json --scene-only
```

Check actual supplied text, if available, with `--actual submitted.txt`. Even exact equality is not provider attestation. No audit is marked executed; a matching text file alone cannot establish delivery or scene quality. Output guide/asset binding remains subject to the existing visual-engine and collaboration evidence procedures.

## 4. Tool handoff and failure recovery

Prefer a verified interface accepting independent prompt and role-bound assets. For a context-driven tool, present only the current scene's approved natural-language goal adjacent to execution; this reduces noise but cannot enforce context isolation. Explicitly report exploratory status. Do not pass plan hashes, documentation, filenames, histories or review notes as image instructions; do not claim a model used files merely because they exist. Never switch or purchase a rendering service without authorization. If two attempts fail in the same way, stop automatic retries and diagnose routing, context and tool capabilities. For a scene-only request receiving a release infographic, reject immediately and review the delivery boundary before another call.

## 5. Reproducible examples

Use the current `assets/knowledge-examples/` fixtures and `validation-v085.md`. These are design/compile checks, not default styles, provider requests or passed visuals.
