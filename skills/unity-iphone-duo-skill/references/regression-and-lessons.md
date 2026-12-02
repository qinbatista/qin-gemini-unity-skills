# Duo regressions and lessons

Use this reference to select cases for a repair, conduct a wider UI review, or preserve a finding for the next game.

## Select the useful device cases

| Case | Observe and exercise |
| --- | --- |
| Inner batch | Start unfolded. Cold-launch, confirm full window coverage, complete all planned inner routes, poses and touch checks, and leave an affected page mounted. |
| Single live fold | Capture the inner page, close once, confirm the lit outer game window and exercise the preserved page before a cold launch. |
| Outer batch | Stay folded through the outer cold launch, supported rotations, lens clearance, bottom controls and all remaining routes. Run additional transfer directions in automated local replay. |
| Supported rotation or Split View | Check the actual viewport, safe area and local exclusions. Include a same-size origin or inset change when applicable. Label Split View separately from a full-screen case. |
| Modal and scroll flow | Open through its normal control, scroll to the final complete row, tap a fixed action, dismiss any nested modal and return to the exact origin. Try the surrounding actions after input is restored. |
| Whole-page audit | Inventory the game's reachable pages and their normal actions. Include settings and lists, any inventory filters and empty states, meaningful detail views and gameplay HUD controls. Exercise error, retry and dismissal where available. Use only authorized side effects. |

Bundle necessary physical movement and unlock steps into one handoff when feasible. Let the owner choose OS permissions. Drive the remaining actions with the authorized runner and verify the lit panel yourself. When the device is unavailable, disconnected or in another mode, continue the independent checks and report the exact physical case pending.

An Editor profile or Simulator case provides evidence for the geometry it exercises. Captures provide evidence for the rendered states they show. Touch coverage requires an actual action and its observed outcome. Keep proof for the final package separate from earlier audit builds. [Unity runtime and artifact evidence](../../unity-testing-skill/references/runtime-and-artifact-evidence.md#capture-the-active-display).

## Reuse the known failure checks

| Symptom | Diagnosis and regression |
| --- | --- |
| The inner display shows a small centered app or leaves side margins | Check native foreground window coverage and launch settings before touching Unity layout. Check the physical inner cold launch and exercise the inverse transition in a labeled local replay. |
| A capture rotates or looks like the old display and taps miss | Check active panel, foreground app window and orientation on the same observation. Separate raster orientation from the touch coordinate space. Reacquire the target after settling. |
| The bottom shelf floats or the tools spread across the pane | Check ancestor safe-area padding and the authored bottom anchor. Measure painted shelf-to-edge clearance, equal icon height, neighboring gaps and each slot's distinct action. |
| The main gameplay subject shrinks or the visible rim misses input | Compare the live camera framing and input projection in the current playfield. Check visible size and drag from the painted rim after a resize. |
| Button text drifts, rounded ends distort, or resource icons appear black, translucent or compressed | Compare glyph ink with the painted button center. Inspect the cap slice or uniform aspect fit, icon slot, atlas padding and resolved tint or opacity in its real state. Keep the actual enabled or disabled behavior. |
| A popup footer touches the frame, offers clip, or a backpack heading collides with its close control | Measure transparent artwork trim separately. Reserve space for fixed controls and a full scroll row, then reflow or scroll the body. Verify the final row, both tabs or a nested return, and an actual neighboring hit. |
| An error panel opens but checkout or another service is unavailable | Test the visible state, retry and dismissal on the installed game. Record the provider result and the transaction as separate outcomes. |
| A diagnostic overlay covers a player control | Confirm which build or feature enables it. Verify the shipped or intended test profile with the gameplay surface clear. Keep diagnostics with their existing debug owner. |

## Record the regression and the lesson

At the end of the task, update the receiving project's existing test map with a stable replay when the incident exposed a missed case. Record the finding through its existing project-memory owner. Use one entry for a repeated issue and preserve earlier failed attempts in its history.

| Field | Keep |
| --- | --- |
| Symptom and trigger | Page or scene, action, prior state, display and pose, orientation, window mode, and the exact build that exhibited it. |
| Root cause and scope | Evidence isolating the native window, runtime geometry, layout, input, art or provider owner. Say whether the defect is game-specific or belongs to a reusable rule. |
| Fix and replay | Changed owner and scoped fix, minimal reproducible actions, expected rendered and native outcomes, and the before/after evidence reference. |
| Verification and limits | Exact tested revision, runtime and checked poses. Record missing physical, provider or account-state coverage explicitly. |

When a verified finding changes the reusable method, revise this reference or its owning shared Unity Skill and verify it before applying that new rule to further game changes. Promote the reusable symptom, decision and proving check. Keep game-specific values, sensitive identifiers and dated incident details with the game. Use the receiving project's configured Obsidian owner for durable findings where available. Unresolved causes remain recorded with their actual evidence. [Project Memory closeout](https://github.com/qinbatista/qin-codex-skills/blob/master/project-memory-skill/SKILL.md#inline-guidance-memory-and-resource-closure).
