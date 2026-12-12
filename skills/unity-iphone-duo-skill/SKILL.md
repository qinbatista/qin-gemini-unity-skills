---
name: unity-iphone-duo-skill
description: Diagnose Unity games on iPhone Duo across cover and unfolded displays, including rotation, live folding, launch and touch.
---

# Unity iPhone Duo

**Project rules come first.** Follow the game's registered workflows. Use the [standalone CLI gate](../unity-code-skill/references/unity-cli.md#standalone-cli) when permitted and no project or registered shared owner governs Unity CLI.

For a linked game, start at its registered YoFaAssets task entry. Use `ui-screen-adaptation` for layout, `ui-button-test` for navigation and touch, and `unity-game-testing` for device acceptance as applicable. Open [Unity Tech Explain](../unity-tech-explain-skill/SKILL.md) for technical explanations.

Use the game's [layout rules](../unity-ui-skill/SKILL.md#adapt-an-existing-screen) and [packaging owner](../unity-testing-skill/SKILL.md#test-packaging). For registered local iOS tests, follow the project's selected destination and Duo default when it has one. Preserve the approved package identity, assets, saved profile and user data.

For a failure after a fold, compare a cold launch in the final posture with a live transition to it. Record which window received the touch and where the intended control rendered.

## Choose an operation

| Symptom or request | Start here |
| --- | --- |
| Ordinary phones stay portrait while the Duo cover requires landscape | [Identify the actual game window](#identify-the-actual-game-window), then apply the [portrait game's wide-window policy](../unity-ui-skill/references/screen-profiles.md#verify-the-wide-window-of-a-portrait-game). Read back the host orientation and restore the ordinary policy on exit. |
| The unfolded app looks phone-sized, letterboxed or split across the wrong pane | [Identify the actual game window](#identify-the-actual-game-window). |
| The avatar, Back or Settings crowds the glass in Split View | [Clear rounded window corners](../unity-ui-skill/references/screen-adaptation.md#clear-rounded-window-corners). |
| Controls drift, overlap, shrink, clip or respond in the wrong place after folding | [Repair layout and touch together](#repair-layout-and-touch-together). |
| Test both displays, rotation, an open popup or a live gameplay flow | [Run the device sequence](#run-the-device-sequence). |
| Repeat a known failure or preserve a new lesson | [Regression and lesson reference](references/regression-and-lessons.md). |

Review [runtime costs](../unity-performance-skill/SKILL.md#review-every-unity-task) for affected Unity work and [share verified improvements](../unity-code-skill/references/contributing.md#submit-a-skill-change).

## Identify the actual game window

1. Identify the project's formal scene, mounted UI host, build or installed revision, supported orientations and expected window mode. Use the current foreground game's window during capture. Record the lit display, window rectangle and orientation, Player viewport, safe area, cutouts and screenshot raster. Keep window points, Player pixels and panel units distinct.
2. Confirm the active panel before every capture. On a compatible Mac, query the authorized device's current displays through the registered CoreDevice runner. Use an app-window capture for layout and the active panel capture when checking full-pane coverage or an OS overlay. Compare both with the expected scene. A split window, lock screen, permission prompt or stale portrait raster invalidates a full-screen touch plan. [Capture the active display](../unity-testing-skill/references/runtime-and-artifact-evidence.md#capture-the-active-display).
3. If the native window is already wrong at cold launch, inspect the actual exported SDK, scene resizing and compatibility settings through the packaging owner. When the window is correct and mounted UI is wrong, trace the game's runtime layout, canvas or panel scale, and input coordinate owner. Compare the first failing layer before changing a shared rule. [Apple's iPhone Duo preparation guide](https://developer.apple.com/iphone-duo/prepare/).

## Repair layout and touch together

- Derive the composition from the active usable pane and the real obstructions. Re-evaluate after rotation, fold, focus recovery, or an inset or window-origin change even when width and height stay the same. Convert from Player-window geometry to panel coordinates once. An already applied inset should contribute zero additional offset. Preserve the mounted page, modal, selection and return target when supported. [Unity Player safe area](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/Screen-safeArea.html) · [UI Toolkit geometry event](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/UIElements.GeometryChangedEvent.html).
- For a first-line resource header, place Settings or Return at the nearest safe right edge. Measure positive clearance for its painted trim and hit target against the active camera or rounded glass. Fit every declared counter between the corner actions on the same centerline. Check both a minimum gap and the maximum intended margin.
- Keep full-bleed scenery, gameplay framing, the HUD, bottom actions and the modal region independently anchored. Apply the game's authored uniform scale, positive gaps and minimum readable sizes. Inspect the painted edge, transparent trim and hit bounds of neighboring groups. Reflow when the space cannot fit both controls and text. [Foreground spacing](../unity-ui-skill/references/layout-and-input.md#keep-visible-ui-groups-separated).
- Keep a declared edge-anchored tool shelf at its intended bottom position. Move its compact, centered row as a group only for a relevant obstruction. Observe equal painted heights and actual spacing, then tap each slot. Fit the gameplay subject into the area between HUD and tools, and verify its edge can still be dragged. Center action text within the painted button face, preserve round caps, and check icon proportions and tint in both enabled and disabled states. [Protect the gameplay subject](../unity-ui-skill/references/screen-adaptation.md#protect-the-subject-when-the-window-changes-shape).
- Give a modal's title, close button, scroll viewport and fixed actions their own room. Preserve at least one fully visible actionable row in a scroller and allow the last row to be reached. Exercise the close action, nested return and modal input shielding. Use real localized copy, empty states, and available loading and error states. [Native button and return checks](../unity-ui-skill/references/layout-and-input.md#check-buttons-and-destination-pages).

## Run the device sequence

1. Reproduce on the real mounted flow. Replay the affected profiles through the game's Unity runner before packaging a fix. For device acceptance, use the authorized physical Duo when available. Identify a compatible Simulator or Editor geometry replay separately and leave physical transfer pending when it cannot be observed. Verify the exact installed package before accepting a device result. [Package identity](../unity-testing-skill/references/runtime-and-artifact-evidence.md#preserve-and-verify-package-identity).
2. **Inner display first.** Cold-launch already unfolded. Finish every planned inner scene, modal, locale, orientation, supported window mode and action on this installed build. Capture the full foreground window and verify its side edges. Resolve inner failures before leaving this batch. [Duo profile details](../unity-ui-skill/references/screen-profiles.md#capture-each-iphone-duo-display-separately)
3. **Fold once with the game running.** Leave a representative page or modal mounted. Record its state and a native interaction on the inner display. Close the hinge once, wait for stable outer window geometry, capture the same state and exercise its action or dismissal before restarting the app. Use the native game harness or XCTest. [XCTest screenshot evidence](https://developer.apple.com/documentation/xcuiautomation/xcuiscreenshot)
4. **Outer display second.** Cold-launch while folded and finish every outer scene, modal, locale, supported turn and action together. Attach each result to the installed build and lit display. Exercise reverse and repeated transfers in local geometry replay. If a later build changes tested behavior, record the earlier build separately and name any final-build physical cases still outstanding. [Regression cases](references/regression-and-lessons.md#record-the-regression-and-the-lesson)

## Measure a masked capture

With a genuine alpha-masked capture, run [check_corner_clearance.py](scripts/check_corner_clearance.py) with Python and Pillow. Pass the PNG, `--paint x,y,width,height`, `--hit x,y,width,height` and `--gap pixels`. Project both boxes into that capture's top-left pixel coordinates, including the split-window origin and scale. The tool measures how far each rectangle can expand on all four sides inside fully visible pixels. A negative result means the rectangle already crosses the mask. Check divider clearance and gestures separately.
