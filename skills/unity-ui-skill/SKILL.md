---
name: unity-ui-skill
description: Build and adapt Unity UI Toolkit screens for safe areas, orientation changes, localized text, artwork and touch input.
---

# Unity UI

**Project rules come first.** Follow the project's rules and registered workflows. Use the [standalone CLI gate](../unity-code-skill/references/unity-cli.md#standalone-cli) when permitted and no project or registered shared owner governs Unity CLI.

Use [Unity Tech Explain](../unity-tech-explain-skill/SKILL.md) when explaining how a Unity Skill, feature or code path works.

Treat the Skill's methods as adaptable defaults. Use the approach that best fits the task and [share reusable improvements](../unity-code-skill/references/contributing.md#submit-a-skill-change). Before finishing Unity work, [review the affected runtime costs](../unity-performance-skill/SKILL.md#review-every-unity-task).

Read the selected headings by link or [section reader](../unity-code-skill/scripts/read_topic.py). Audit any Unity image touched via [Assets](../unity-assets-skill/SKILL.md#admit-artwork-and-textures).

Use Unity UI Toolkit for screen adaptation. Start with the [adaptation guide](references/adaptation-guide.md) and fill one [screen record](references/screen-adaptation-record.md) for the production UXML tree. Its five sections cover the surface, window policy, regions, exceptions and acceptance. For linked work use `unity-ui-build` for construction, `ui-screen-adaptation` for viewport rules and `ui-button-test` for input replay. [Read the illustrated web guide](https://qinbatista.github.io/qin-unity-skills/)

For a control that looks aligned but misses taps, compare the panel coordinates of one real pointer event with the resolved element bounds and the picked target before changing artwork or padding.

## Choose an operation

For a new screen follow [Build a screen](#build-a-screen). For an existing page start with [Adapt an existing screen](#adapt-an-existing-screen). Apply [per-interface admission](references/screen-adaptation.md#admit-each-new-interface) and register [minimum painted gaps](references/screen-adaptation.md#register-visible-spacing) for each affected surface, including child overlays and code-created controls.

| Problem | Read and verify |
| --- | --- |
| A menu page, payment view or dialog drops the header or main navigation | [Keep the declared menu shell mounted](references/adaptation-guide.md#keep-the-declared-menu-shell-mounted). Test the genuine page controls while the overlay is visible. |
| A new or existing surface needs a reusable layout specification | [Apply the common rules](references/adaptation-guide.md) using the [screen record](references/screen-adaptation-record.md). Compare the [completed shop example](references/gold-panner.md#worked-shop-record). |
| A portrait game must enter landscape on a confirmed foldable display | [Gold Panner orientation policy and reflow](references/gold-panner.md#portrait-game-in-a-landscape-window). Verify both cover turns, inner cold launch, open-page transfer and restoration. |
| All screens, states, locales and supported devices in a game | [Register the game and run whole-game UI verification](references/layout-and-input.md#run-whole-game-ui-verification). Reconcile production discovery with the registry before running the native matrix. |
| Wrong button, duplicate input or broken return route | [Buttons and destination pages](references/layout-and-input.md#check-buttons-and-destination-pages). Replay the actual hit, destination and return. |
| Text clipped or stale after a language change | [Verify each locale](references/layout-and-input.md#verify-each-locale) at the affected viewport. For missing keys, new copy or formatting use [text binding](references/layout-and-input.md#bind-player-facing-text-by-key). |
| Incorrect size, inset, notch, orientation or fold | [Adapt an existing screen](#adapt-an-existing-screen). On iPhone, [measure the live window, point-sized controls and Duo pose changes](references/screen-adaptation.md#measure-iphone-fit-in-the-running-player). |
| iPhone Duo layout differs on the outer and inner displays or after a live fold | [Unity iPhone Duo](../unity-iphone-duo-skill/SKILL.md). For controls near the glass, see [Clear rounded window corners](references/screen-adaptation.md#clear-rounded-window-corners). |
| A shop illustration crowds its stock list or pinned controls | [Fit an illustrated stock list](references/layout-and-input.md#fit-an-illustrated-stock-list). Measure complete, tappable rows alongside the HUD, action and dock. |
| Visible UI surfaces touch, crowd, or overlap | [Keep visible UI groups separated](references/layout-and-input.md#keep-visible-ui-groups-separated). Verify the painted edges and neighboring hit targets after resizing. |
| UXML grows a second tree, a reused row binds the wrong item, or USS differs from the design | [Import and inspect the mounted tree](references/layout-and-input.md#import-and-inspect-the-mounted-tree). |
| Controls become tiny on the cover display or oversized when unfolded | [Set bounds for each group](references/screen-adaptation.md#set-bounds-for-each-group) and replay the pane change with the screen open. |
| A press feels inert, changes its hit box or leaves a recycled row highlighted | [Give actions visible feedback](references/layout-and-input.md#give-actions-visible-feedback). |
| Whole-game UI for a portrait-designed game on phones, tablets and foldables | [Portrait game UI matrix](references/screen-profiles.md#portrait-game-ui-matrix) and [wide-window review](references/screen-profiles.md#verify-the-wide-window-of-a-portrait-game). |
| Generate, crop or replace a UI component at the game's authored size | [Size UI artwork](references/artwork-intake.md#size-ui-artwork). Compare the export's painted bounds with the actual component and its same-game reference in baseline pixels. For an approved replacement, [delete the old version](../unity-assets-skill/SKILL.md#replace-an-asset-and-delete-the-old-version). |
| Wrong, sliced or split artwork | [Source and component identity](references/artwork-intake.md#source-component-and-instance-identity) or [YoFaAssets split handoff](references/artwork-intake.md#yofaassets-split-to-unity). Audit each touched image through Assets. |
| A panel or button needs several sizes or ships a large bitmap per size | [Resize buttons and panels](references/artwork-intake.md#resize-buttons-and-panels) with a shared backing, fixed corners and a stretched or tiled center. |
| Artwork stretched after resizing or captions squeezed into a navigation row | [UI Toolkit artwork and navigation](references/screen-adaptation.md#ui-toolkit-artwork-and-navigation). Verify original proportions, caption ink and actual button hits. |

## Adapt an existing screen

1. Open the real scene entry, identify its mounted UXML/USS and record the [surface and window policy](references/screen-adaptation-record.md). Reuse the game's [profile configuration and geometry owner](references/screen-profiles.md#choose-a-composition). Adopt the bundled [configuration](assets/screen-layouts.json) and [reader](assets/ScreenLayoutPolicy.cs) together when the project lacks an equivalent.
2. [Scale uniformly](references/screen-adaptation.md#scale-and-geometry-ownership) from the authored viewport. Keep artwork proportions, painted bounds and hit targets together. Select a composition by usable window shape, then apply [local obstructions](references/screen-profiles.md#apply-hardware-and-system-geometry) from the current window and confirmed active display. Keep full-window scenery and per-group foreground placement independent.
3. [Set bounds for each group](references/screen-adaptation.md#set-bounds-for-each-group) and run the [portrait game UI matrix](references/screen-profiles.md#portrait-game-ui-matrix) for portrait-designed games. Include the [wide-window review](references/screen-profiles.md#verify-the-wide-window-of-a-portrait-game) for supported tablet, unfolded or resizable windows. Use the [screen adaptation regression](references/screen-profiles.md#screen-adaptation-regression) to verify actual window and display changes. For iPhone Duo, use the top row left of the lens in outer upright portrait, the projected aperture in each supported landscape turn, and the inner window's current geometry in its active orientation.

## Build a screen

1. Use [artwork intake](references/artwork-intake.md#source-component-and-instance-identity) to bind accepted art to its page, state and component. [Size new or cropped artwork](references/artwork-intake.md#size-ui-artwork) to the receiving layout. Reuse shared assets and find the data and localization owners.
2. Build the screen in UI Toolkit. Put related labels, icons and controls in [semantic groups and reusable templates](references/layout-and-input.md#hierarchy-and-reuse). Keep structure in UXML, layout and visual states in USS, and bindings and actions in C#. [Inspect the mounted tree](references/layout-and-input.md#import-and-inspect-the-mounted-tree) in the project's Unity version. For a mixed project, locate existing Canvas input and sorting owners before mounting the Toolkit surface.
3. [Localize](references/layout-and-input.md#localized-content) from the first screen, even for a single-language release. Use stable locale keys for all player-facing copy and support formatting, fonts and language refresh.
4. Start new screens with the [screen layout configuration](assets/screen-layouts.json). Select a [base composition and local overlays](references/screen-profiles.md) and apply [uniform scaling](references/screen-adaptation.md). On the confirmed iPhone Duo outer display, place the adjacent action beside the upper-right camera and [fit the top resource row](references/adaptation-guide.md#fit-the-top-resource-row) at its declared center before using a second line. Project that same aperture for both landscape turns. The inner display uses the active window geometry in both orientations. Verify each supported pose through the [Duo capture rules](references/screen-profiles.md#capture-each-iphone-duo-display-separately).
5. Give each interactive screen [visible feedback](references/layout-and-input.md#give-actions-visible-feedback). Reopen the real entry. Run the [language, state and viewport matrix](references/layout-and-input.md#verify-each-locale) and inspect rendered text, [component sizes](references/screen-adaptation.md#set-bounds-for-each-group) and hit regions. Exercise focus, actions and the return route through [buttons and destination pages](references/layout-and-input.md#check-buttons-and-destination-pages). Write all UI screenshots, capture videos, and Unity CLI verification folders inside `<project>/Cache/temp-<task>/` (unless another destination is explicitly declared; see [Unity CLI and recording output locations](../unity-code-skill/references/unity-cli.md#unity-cli-and-recording-output-locations)), never into `Delivery/` or `Deliver/`, and clean them up immediately on delivery.
