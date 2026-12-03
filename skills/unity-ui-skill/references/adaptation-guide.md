# UI Toolkit screen adaptation

Use one screen record for a HUD, shop, inventory, dialog or gameplay overlay. It tells the next engineer where each group belongs, what it may do when space runs out, and which real action proves the result. The same fields work across games. Each game supplies its own minimum sizes, artwork, orientation policy and supported states. [Blank screen record](screen-adaptation-record.md) · [Completed Gold Panner shop record](gold-panner.md#worked-shop-record)

## Start from the mounted screen

Open the page through its production route. Identify its UIDocument or PanelRenderer, PanelSettings, UXML, USS and controller. Name each independent group in that tree. Include persistent chrome supplied by the parent and dialogs created in code. A standalone shop and a shop mounted inside Camp can have the same UXML and different usable space.

Put the region structure and reading order in UXML. Use USS classes for the approved arrangements and visual states. Let one C# owner read current window geometry and apply classes or local offsets to the mounted elements. Keep focus, scroll position, selected item and action bindings with that instance. The game-wide profile and geometry reader feed every screen record. [Screen profiles and binding](screen-profiles.md#bind-the-result)

## Keep the declared menu shell mounted

When the receiving game declares a shared header and navigation bar across its menu, list the routes that inherit them. Include child pages, payment, recovery, confirmation and error views. Record any gameplay scene with its own HUD and input owner. Let the shell own the actual header and navigation instances, their order, anchors, painted backing and actions. Change the content host when a page opens. A resize preserves the same page, control instances and authored composition. Use the remaining body space for a list, scroll view or dialog.

For a modal inside this shell, fit the card and its input shield between the painted header and navigation. The shield blocks the underlying body. Keep the declared shell controls visible and operable. On a shell action, dismiss or replace the current body through its normal navigation owner. Verify the intended destination and one action per tap. Give an external platform purchase sheet or a separately owned gameplay scene its own window and input record.

Open each affected page through the production menu and keep it open while resizing, rotating or folding. Compare its actual shell nodes, order, painted edges and touch bounds with the home page at the same geometry. Save the full frame with the modal visible, hit each declared action and an obscured body target, then return to the original route and focus. Reopen the modal between navigation trials. A passing close-and-return alone establishes only that path.

## Choose the space before placing the group

| Region | Placement rule | Smallest useful check |
| --- | --- | --- |
| Backdrop or scenery | Cover the viewport proportionally. Identify protected landmarks when cropping. Let approved art extend into passive space. | Inspect all four edges and the subject in the foreground pane. |
| Header or resource row | Give each corner and the middle group a declared anchor. Account for a local obstruction only where its bounds meet the group. | Measure the painted frame and pick the outer edge of each action in both asymmetric turns. |
| Playfield | Fit the visible subject into the band between the painted header and the highest footer control. Share the active camera projection with input. | Drag near the visible rim and observe the gameplay response. |
| List or grid | Subtract fixed chrome and gutters first. Choose columns from the usable container width and the minimum readable item width. Give variable content a ScrollView. | Reach the first and last complete item with the longest supported label. |
| Footer or navigation | Give the backing and the live controls separate bounds. Extend a sliced or tiled backing and keep controls at their declared centers and minimum hit sizes. | Check the final painted row, gap between adjacent targets, last action and bottom gesture clearance. |
| Dialog or sheet | Cover the window with the scrim. Keep the title, Close and primary action on one usable pane. Scroll the variable body. | Open, scroll, cancel and reopen. Check the picked element, shielding and restored focus. |

For an ordinary window, use the current app viewport. A separating hinge divides it into contiguous panes. Select a foreground pane according to the game's policy and intersect its content area with current safe bounds. A nonseparating crease is a local reservation if it obscures a group. Record which coordinate frame owns every anchor. A pane midpoint, a safe-area midpoint and the center of a painted frame can all differ. [Group centering](screen-adaptation.md#center-a-group-within-its-declared-bounds)

## Apply the scale and reservations once

1. Choose the authored composition for the usable shape. In linked projects the portrait reference is 2160 × 3840 and the landscape reference is 3840 × 2160. Record any logical projection used by that screen. At 1080 × 1920 the portrait pixel multiplier is 0.5.
2. Use the uniform fit `min(viewportWidth / referenceWidth, viewportHeight / referenceHeight)` for reference-pixel dimensions, margins and offsets. If PanelSettings already supplies that projection, set the corresponding logical values once. Measure the usable pane to decide how the groups reflow. Icons, circular subjects and hit regions keep their proportions. [Scale and geometry ownership](screen-adaptation.md#scale-and-geometry-ownership)
3. Read the foreground app window, its origin, scale, safe rectangle, local cutouts and reported fold. Convert into the mounted panel's coordinates once. For a bottom-left Player-pixel rectangle, the top-left edges are `(xMin, H - yMax)` and `(xMax, H - yMin)`. Map both through `RuntimePanelUtils.ScreenToPanel` for a screen-space panel. A child inside an already-inset parent consumes the parent's local rectangle. [Unity safe area](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/Screen-safeArea.html) · [Unity screen-to-panel conversion](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/UIElements.RuntimePanelUtils.ScreenToPanel.html)
4. Observe the mounted host's settled geometry and the platform's display, orientation and reservation changes. A window can move, acquire a hinge or change exposed corners while its dimensions stay constant. Recompute from the authored anchors, clear obsolete inline overrides and unregister subscriptions when the tree detaches. Applying identical geometry twice must produce the same positions. [Unity geometry event](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/UIElements.GeometryChangedEvent.html)

## Reflow when the controls stop fitting

Calculate the required group width from painted or interactive extents, whichever is larger, plus the declared gutters. Compare it with the group's clear interval at its actual height. Reserve fixed headers, footers and modal actions before budgeting body height. Measure real glyphs, outlines and touch regions under the current font, locale and panel scale.

If a group meets its floors, keep its authored order and offsets. If it fails, change the affected region using its approved second row, alternate column or scrolling body. For example, a two-column shop needs room for a tappable navigation row on one side and a complete item, price and action on the other. A wide window split by a hinge can still require a single-column shop. Size the columns from the selected pane. Enter and leave the breakpoint with the same tab and item selected. [Stock lists](layout-and-input.md#fit-an-illustrated-stock-list)

Use a local exception when a measured collision, authored landmark or confirmed device policy needs a different result. Record its trigger, group, permitted adjustment, exit and regression pair. Compare the obstructed case with a clear case of the same size. Use the portable profile IDs for geometry and keep the game-specific policy beside the affected group. [Gold Panner cases](gold-panner.md)

## Fit the top resource row

Start at the authored first-line height. Place each corner action at its clear outer margin. When a precise corner camera obstructs an action, move that action horizontally until its visible artwork and touch target clear the local reservation and required gutter. Use the settled corner geometry for the next step.

Keep the designated central artwork on its declared anchor, such as the middle coin frame on the active pane midpoint. Lay out every neighboring resource on that centerline. Try the authored row, then its approved compact spacing and proportional bar sizes. Preserve each control's registered minimum text size, full touch target and positive gutter. At each trial, compare the union of artwork and touch bounds for every control with its neighbors, pane edges and local obstructions at that height. For a first-line HUD with a pane-centered resource, prefer the pane midpoint across display types. When even the compact group cannot fit at that midpoint, clamp its center to the nearest position inside the clear interval before considering another line. Keep Settings or Return close to the nearer active glass or reservation edge, with its actual trim and hit bounds fully clear. When only a broad safe inset is known, use its reported edge as the boundary. Measure the clear interval between the corner controls inside that boundary, including on an unidentified display.

Use the first readable trial that fits. If the compact group cannot fit anywhere on the clear line, move the whole resource group down just far enough for its full bounds and gutters to clear the obstruction or corner controls. Keep its center anchor and order. Recheck the body below it. Recompute from the original first line on every resize or reservation change.

| Native replay on the same mounted screen | Expected result |
| --- | --- |
| Clear window at a size that accommodates the row | Corners and resources share the first line. Record its Y and the middle artwork's center X. |
| Same size, top-right aperture, Settings shifted left of it | A clear authored or compact row stays on the first line. Verify all resource artwork, touch bounds and the gap to Settings. |
| Same size, asymmetric safe inset with no device identity | Keep the inset reserved. If all controls fit between the corner actions, keep their first-line height and move the resource group only as far as necessary. |
| Same size, expanded or centered reservation leaves no interval for the compact row | The resources descend together. Clear corners retain their first-line positions and the middle artwork retains its center X. |
| Resize through the compact minimum, then widen and remove the reservation | At the first failing width the full group clears the corners below. Restoring the initial geometry restores the original positions, focus and open page. |

Save the actual pane, reservation, row Y, center error, nearest painted and touch gaps, and a full frame for each transition. Pick the outer edges of the two corner actions and each resource in their owning scenes. Include the longest supported labels or values. [Gold Panner header](gold-panner.md#header-and-glass)

## Accept the record in the player

Exercise every supported profile, registered state and installed locale for the changed surface. Include a compact pane, both sides of each changed fit threshold, a wide clear window and asymmetric reservations. Open a scrolled list or a modal, rotate or fold, interact on the new pane, restore and return. Check the actual foreground artwork, glyphs and nearest painted gaps as well as native picks and destinations.

Record the source revision, actual runtime, window versus capture size, input source and missing cases. An Editor replay exercises its supplied geometry. A Simulator or physical Player can establish the native window it actually received. A physical fold or finger gesture needs its own observation. Use the existing receiver inventory and native evidence format for results. [Per-interface evidence](screen-adaptation.md#native-admission-evidence-format) · [Whole-game inventory](layout-and-input.md#register-the-game)
