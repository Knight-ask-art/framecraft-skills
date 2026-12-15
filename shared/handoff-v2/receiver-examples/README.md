# Synthetic prepare-only integration example

The original handoff in `../examples/handoff.json` is the supplied RC2 synthetic ceramic still-life design. These two local input records are deliberately synthetic; they do not authorize generation, establish actual ChatGPT capability, assert model identity, or contain actual visual review. Run from skill root:

```sh
python scripts/sunburst_handoff.py prepare assets/handoff-v2/examples/handoff.json assets/handoff-v2/receiver-examples/host-intent.json assets/handoff-v2/receiver-examples/interface-observation.json ./synthetic-plan
```

Expected: a structurally compiled pending draft and plan, 21 mapped context/relation/lock obligations, no attachments, model `unknown`, no execution. The review template contains unknown statuses and a null reviewer; it is not an accepted review. Never submit this fixture as a real image task. For actual work, replace these local inputs with real frozen user/primary intent and independently observed interface facts; follow `references/sunburst-handoff-rc2.md` and `references/handoff-receiver-local-format.md`. Synthetic output images and successful fixture checks are not model tests.
