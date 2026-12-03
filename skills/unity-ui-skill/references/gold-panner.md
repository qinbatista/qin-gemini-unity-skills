# Gold Panner on iPhone Duo

Gold Panner (GoldRush) was designed for upright play. Its Camp and River use the same account header but have different content, bottom controls and input. Turning the outer display exposed two independent problems. The app had to receive an allowed landscape window, and the mounted UI had to compose itself inside the space that window actually provided.

Gold Panner first runs its full-window Unity replay locally. The Mac then runs the iOS checks on the paired iPhone Duo. Android UI checks use a task-owned virtual device. The game retains the test evidence and deletes the guest and its writable data after verification.

## Portrait game in a landscape window

The game first required the confirmed Duo outer display to use landscape (`6f6f4ba8`). A later revision enabled upright portrait on that display as well and kept both landscape turns (`69b42f62`). Ordinary phones still launch upright. The native adapter reads the active built-in display, applies the allowed orientations on entry, and restores the project's orientation flags when it leaves that policy. The game's development-only inner-landscape review is a separate test path.

For a future portrait game that **requires** landscape on the cover display, declare that exception on the confirmed cover. The bundled reader accepts `edgeActions.duoOuterOrientation = "landscape"` for this policy or `"portrait-and-landscape"` for the later Gold Panner behavior. Its inner-display branch permits upright and both turns. A receiver that requires landscape on the inner display too needs an explicit inner policy in its native orientation owner. The JSON reader selects allowed poses. The native host applies them, then UI Toolkit lays out the window the host returns. [Profile data](../assets/screen-layouts.json) · [Geometry reader](../assets/ScreenLayoutPolicy.cs)

| Observed window | What to lay out | What to replay |
| --- | --- | --- |
| Ordinary phone or unidentified display | Keep the game's declared orientation policy. Use current window geometry and ordinary safe bounds. | Compare a clear phone window with a Duo-sized ordinary window. Dimensions alone cannot establish cover identity. |
| Outer upright, when allowed | The upper-right lens and its active reservation bound the corner controls. Fit the three resource bars on the corner centerline, as close to the pane midpoint as the clear interval allows. | Compare a clear window, the side lens with Settings to its left and a genuinely overlapping expanded reservation at the same size. Resize below the compact minimum and restore. |
| Outer, turned counterclockwise from upright | The aperture lands at the upper left. Reserve the space at that end of the header. | Tap the leading control, inspect the middle frame and compare with the clear turn. |
| Outer, turned clockwise from upright | The aperture lands at the lower right. Restore clear top anchors and clear the affected footer artwork and hits. | Tap the last bottom control and return to the first turn. Measure top and bottom clearance independently. |
| Inner, upright or landscape | Discard the cover aperture when the active display changes. Read the inner window's origin, safe bounds and current reservations. | Cold-launch already unfolded and finish the entire inner batch. Compare the mounted page and native hit across the single fold into the outer batch. |
| Split or tabletop window | Keep interactive groups inside one continuous foreground pane. Let approved scenery fill the passive pane. Use the actual exposed corner and divider edges. | Switch pane sides with equal dimensions. Change the hinge with a modal open, then restore the window and test dismissal. |

Allow a portrait-first screen to use a landscape composition as soon as its **usable pane** supports it. Keep the same UXML tree, reading order and action IDs. Budget persistent chrome first. Place compatible groups side by side only when both have room for readable content and usable targets. Restore portrait coordinates and USS classes when the pane narrows. [Wide-window review](screen-profiles.md#verify-the-wide-window-of-a-portrait-game)

## Small failures and their regressions

### Header and glass

- **The coin bar looked off-center after rotation.** Centering the containing row in an asymmetric safe rectangle moved the painted middle coin frame. Gold Panner prefers the pane midpoint. Both Duo panes and unidentified windows with an asymmetric safe edge use the nearest clear center on the top line when the compact row cannot fit at the pane midpoint. Place stamina, the centered star coin and paid cash on the corner controls’ first line. An upper-right aperture can leave room for all three beside the shifted Settings or Return action. Try readable compact spacing before dropping the group. Only a measured collision or lack of space at the registered minimum admits a second line. Measure the painted middle frame in Camp and River and pick all three resource actions and both corner controls. [Matched header regressions](adaptation-guide.md#fit-the-top-resource-row). The 1398 × 2034 right-inset replay keeps all five targets operable inside the reported drawable area. Revisions `dea8449a`, `a5ebb90a`, `344919b0`.
- **An avatar fit the rectangular inset but touched the rounded split corner.** The icon, press artwork and hit target have different envelopes. Intersect the current pane with the exposed glass limits, count existing safe clearance once, and reserve the divider-facing margin separately. Replay left and right split origins at the same size and pick the neighboring resource. Revision `1e1c5e24`. [Rounded corners](screen-adaptation.md#clear-rounded-window-corners)
- **The inner header inherited an outer camera gap.** The inactive panel's cutout survived transfer. Bind the reservation to the display and window that produced it, then reread on transfer even at equal dimensions. Compare an automated warm outer-to-inner replay with a clean inner baseline and an ordinary window of the same size. Cover the physical inner cold launch in the inner batch. Revisions `3aa4fb56`, `03951dce`.

### Camp menu and overlays

Production Main keeps the same shared account header and five bottom navigation actions across every Camp page and overlay. Open the cash shop from paid cash, then enter each supported confirmation and recovery state. Keep the original controls mounted in order at their Camp anchors. Paint the five-button wood behind their hit targets. Fit the shop or modal, its scrolling contents and its input shield in the body between the two bars. The released Game scene has its own River tool shelf and gameplay input.

On the native 4K Simplified Chinese cash-shop replay at game revision `01961439`, all five actions were absent while the shop was open and reappeared on its close. Use that opening frame as the regression. Inspect the open shop at each supported size, compare both bars against Camp at the same size, and activate each real navigation action while the shop is still visible. Repeat with the dialog open during a resize. A close followed by the restored Camp frame proves the return path only. [Menu shell procedure](adaptation-guide.md#keep-the-declared-menu-shell-mounted)

### Bottom controls and the playfield

- **The dock was mathematically at the bottom but wood floated above the edge.** Transparent texture trim and rounded ends hid the final painted row. Dock the painted backing to the active pane and position its five tab targets separately. Sample several interior columns on the last raster row, check the exposed corners and tap both end tabs. Revisions `6a113eea`, `13b5e83b`, `5d7df63f`.
- **A wide river shelf spread the tools apart.** The wood may grow across the pane while the equipment stays a centered group of proportional targets and positive gaps. Use an overflow scroller for additional equipment, keep its thumb clear and test the last equipped tool. Preserve the painted wood through the pane's bottom row. Revisions `ca3588cb`, `275e3b73`.
- **The unfolded frame exposed more river but the playable pan was too small.** Measure the clear band between the live HUD and the highest tool or stage action. Fit the pan there, use the same camera for input and cover all four projected corners with the river backdrop. Measure the rim at idle and after the first scoop, then drag near its new edge. Revisions `658852f3`, `e7a5a85a`.

### Shops, lists and dialogs

- **The shop chose a wide layout that spilled through a tabletop hinge.** A nested storefront used a larger host rectangle than the Camp pane it occupied. Read the actual mounted foreground host. Keep the stall and ledger in that pane, with enough room for a complete row and its action. Open the cabinet there and reach all six drawers. Revisions `14e2cdaa`, `84175dfd`.
- **A wide ledger clipped stock text and the navigation covered the last row.** Reserve the original Camp header and five-action dock first. Fit the stall and ledger into the body above the dock, then allocate the ledger's price and purchase columns before fitting the localized item name. Align the painted tabs with the list frame. Pick the first and last available Buy actions with the longest supported copy. Revisions `ea2bc0fe`, `12c5e69f`, `b02c4a66`.
- **The merchant's speech bubble moved on every layout pass.** Its clearance calculation included a margin applied by the preceding pass. Calculate from the authored bubble position and the mounted HUD where their horizontal spans meet. Return to the same viewport with the shop open and compare two settled passes. Revisions `a5fa10cc`, `30612153`.
- **An underlying shop action could receive a touch intended for an open quantity dialog.** Keep the shield above the shop body and under the separately owned Camp bars. Pin Cancel and Confirm inside the usable body, scroll the variable contents and verify that a covered item cannot receive a purchase tap. Verify the shared navigation separately while the dialog is open, then test Cancel and focus return.
- **Bag and Codex content disappeared into the folded artwork.** Keeping the page rectangle inside the pane left the empty-state illustration and specimen details outside their painted slots. Fit each landmark and its caption into the foreground pane. Open the first specimen, return, then inspect the empty bag and its action. Revisions `bc182a8e`, `5d7df63f`.

## Worked shop record

This is the [screen record](screen-adaptation-record.md) filled for the embedded shop. It describes the receiving game's contract and the checks to run after a change.

### Surface

- **Surface ID and route** — `camp-merchant-buy`, mounted root `BuyPage`. Bootstrap → Main → merchant → Buy → quantity dialog → Cancel → the same list.
- **Owners** — Camp mounts the storefront on its active panel. Merchant UXML and USS own the stall, tabs and rows. The storefront controller reads the mounted Camp pane. The shared dock and modal host keep their own actions.
- **States and locales** — Populated and empty stock, refresh, quantity dialog and return. The game exercises Simplified Chinese (`zh-Hans`), English (`en`) and Spanish (`es`) through its installed tables.

### Window policy

- **Orientation** — Upright phone by default. Confirmed Duo panels permit upright and both landscape turns at the reviewed revision.
- **Reference and scale** — The game declares 2160 × 3840 portrait and 3840 × 2160 landscape. Preserve source-art proportions under the panel's uniform fit.
- **Current geometry** — Use the app window for scenery, the selected Camp pane for controls and the settled painted HUD and dock for content limits. Record the active aperture or separating hinge in panel units.
- **Update and restore** — Keep the Buy tab, item and open quantity state through transfer. On return to portrait, release the landscape body offsets and scaling. The same Camp navigation owner positions its five actions on every route.

### Regions

| Group and owner | Bounds and anchor | Portrait → wide layout | Fit and overflow | Painted and hit checks |
| --- | --- | --- | --- | --- |
| Camp header and dock | Same parent, anchors and order as Camp at the same viewport | Both remain in place while the shop body reflows | Keep each original action and its painted backing visible. | Compare both bars with Camp while the shop and quantity dialog are open and exercise their actions. |
| Stall and speech | Body between Camp header and dock | Place the stall above or beside the ledger when the declared fit permits | Fit the original illustration. Use the compact storefront when tall art leaves too few complete rows. | Speech clears both bars and the stock list. |
| Tabs and stock ledger | Between painted tabs and dock, inside active pane | Full-width list → right column | Reserve price and action widths, then fit item copy. Scroll stock in the remaining height. | Painted tab join, first and last Buy action, complete localized glyphs. |
| Quantity dialog | Shield within the shop body between the original Camp bars | Center the card inside the current usable body | Pin Cancel and Confirm. Scroll variable content in a short pane. | The dialog receives both actions. Covered stock ignores the pointer. The header and five navigation actions remain visible and pickable. Cancel restores its opener and quantity. |

### Exceptions

| Trigger and evidence | Affected group | Adjustment and limit | Exit and regression |
| --- | --- | --- | --- |
| Tall portrait art leaves fewer than two complete Buy rows above the dock | Stall and ledger | Select this shop's compact composition together. Keep the minimum for its stock rows. | Return to the tall clear case and compare the original counter line. |
| A separating hinge crosses the available window | Shop foreground | Use the Camp-selected pane for the stall, list and cabinet. Extend only decorative backing beyond it. | Remove the hinge with the shop open, restore columns and pick the last drawer. |

### Acceptance

- **Cases** — The game's registered profiles, three locales and reachable Buy states. Include short portrait, both cover turns, inner landscape and tabletop. Replay the reported 940 × 626 English Buy view with stock on the right and Reset below it. Compare the open shop with Camp at that same size, then repeat in Simplified Chinese and Spanish. The wooden dock must span beneath both columns, with all five original actions at their Camp positions. Capture both views and tap each destination while Buy is open.
- **Live sequence** — On inner, enter Buy, scroll and leave quantity open. Close the hinge once. On outer, verify the same item and quantity, cancel and return to Camp. Also keep Buy open through 940 × 626 → 446 × 792 → 940 × 626 in all three languages. Compare the ledger, Reset, list clip, first and last stock cards, wooden backing and five-action dock on return. Count complete visible rows on every native frame from the first painted stock through settlement and after returning to landscape. Record the item IDs, bounds, scroll offset and consecutive frame numbers alongside the unmodified images.
- **Pass conditions** — Full item names and prices within the paper, positive dock clearance, reachable final stock row, one action per tap, same tab and return target.
- **Evidence** — Save the mounted scene, revision, profile, locale, window and raster sizes, full frame, native pick and action outcome for each result. A historical fix identifies a regression to replay.

## Source and evidence scope

The case descriptions follow committed Gold Panner changes and the game's `ScreenLayouts.json`, `ReservedScreenRegions.ApplyDuoOrientation`, `SharedHudLayout` and Camp/River/merchant test routes. Revision `69b42f62` records an isolated Unity replay of 102 scene, viewport and locale combinations. Revision `020de261` records a repeatable portrait review across twelve portrait layouts and three languages. Those records establish the specific replays they describe. Bind any new claim about physical rotation, a live fold or touch to its installed build and active panel. [Duo capture sequence](screen-profiles.md#capture-each-iphone-duo-display-separately)
