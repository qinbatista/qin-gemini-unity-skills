# Reproduce and compose water

Use the installed editable template for a travelling ripple, falling water mass, free jet, solid impact, opposed jets, waterfall or converging vortex. A single prefab combines an inlet, persistent GPU state, optional receiving surface, collision, and spray. The Skill contains the runtime, native graphs, materials, seven starting recipes, two 2D applications and their independent replays. Watch the seven subjects at their native playback speed in the [30 fps reference film](../assets/fluid-motion.mp4) or [looping GIF](../assets/fluid-motion.gif).

The [2D water matrix](water-scenario-matrix.md) includes overhead XY currents, side-view gates and reservoirs, interactive casts and input limits, with one replay command and a matched physical control for each family.

## Choose the water simulation

Use this entry for 2D water flow and water spells. Use the [profile, prefab and replay guide](water-recipes-2d.md#install-and-author-a-named-effect) for the executable steps and per-case controls. Choose what supplies water, where it can travel and what receives its momentum. For a combined water and star effect, give the fluid its physical driver and attach the stellar rendering to the requested scene or cast phase.

| Water to reproduce | Start from | What to change in a matched replay |
| --- | --- | --- |
| A ripple, falling mass, free jet, jet against a rock, opposing jets, finite waterfall or vortex | [Seven parcel and surface recipes](#choose-and-combine) | Remove the relevant impulse, gravity, solid or inlet. Follow crest position, falling mass, deflection or circulation at the same tick. |
| Water needle opens a curtain on hit, holds, closes and drains | [Combat application](#2d-application-replays) | Disable the recipient collider. Compare the hit time, first wet frame and runoff with the same launch that misses. |
| A dry or wet dam release, filling or draining pool, reversing tide, or repeatedly tilted container | [Side-view channel boundaries](channel-matrix.md) | Hold the gate or port closed, or disconnect the signed force. Compare the front, discharge, wall height and total water area. |
| A boat wake, island, fork, confluence, drain or pond under overhead rain | [Top-down water](topdown-water.md) | Retain the boat or terrain and disable its water drive. Read the XY current, transported tracer, travelling height field and same-clock camera image. |
| A charged, intercepted, redirected, recast or radial water spell | [Interactive casts](spell-water.md) | Move the solid aside, reduce charge or omit the recast and compare particle trajectories, visible reach and retirement. |
| A continuous waterfall splits around a rock and feeds a pool | [Sustained inlet](#2d-application-replays) | Close the inlet during steady flow. Watch the upper sheet drain and measure the remaining water or waves downstream. |
| Current in a river, shore advance and retreat, basin slosh or a custom cove | [Shallow-water channels](channel-water.md#reproduce-the-variants) | Remove the forcing with the bed and walls held fixed. Compare discharge, wet front or the difference between the wall heights. |
| Rain reaching water, a ledge dripping or a fountain returning to a pool | [Inlet composer](#author-a-water-effect-from-parameters) | Track births, vertical velocity and landing. Read the pool response with contact transfer enabled and disabled. |

[Install the editable template](#install-into-a-receiving-game), align the [XY gameplay camera](#side-view-contract), then [replay each selected case](#reproduce-twice-from-the-installed-skill). Keep the seed, clock, camera and scene the same for each physical control. Read both the solver state and the corresponding visible response. For a game example show the water in its receiving camera and name the gameplay input that drove it. Check [refraction and colour reversal](#bind-the-rendering-and-trigger) separately on the moving water.

## Install into a receiving game

Use the game's planning brief to select one subject, its trigger, camera, attachment and sorting layer. Match the reference's free flight, first contact and settling before changing the recipe. Confirm the project's render pipeline and package lock. The supplied receiver uses Unity 6000.6.7f1 with URP, Shader Graph and VFX Graph 17.6.0. The runtime requires a compute-capable GPU with random-write RGBA16F, RGBA32F and RG32F textures as checked by FluidMixSimulation. Run the native replay again when porting to a different editor, pipeline or backend.

From the [tagged Cache workspace](../../unity-code-skill/references/unity-cli.md#unity-cli-and-recording-output-locations), run the [template installer](../scripts/fluid_mixer.py) with the receiving Unity project. Use `py -3 -B` on Windows or `python3 -B` on macOS/Linux. Use the absolute installed Effects Skill path for `<skill>`.

```sh
python3 -B "<skill>/scripts/fluid_mixer.py" --project "/path/to/MyGame" --destination Assets/Effects/Water
```

Drag the named prefab from `Assets/Effects/Water/Variants` under the receiving effect owner. Each variant binds its matching recipe. The gallery and scene-water variants play when enabled. The needle and curtain start on their authored events. For a custom combination, duplicate an asset from `Presets` and assign it to **Recipe** on a variant or on `WaterFluidMixer.prefab`. All child sources are editable. The installer validates the bundled hashes, preserves existing content and reuses an identical installation. One project can have many instances and recipe assets from one installed template. The game owns the renderer settings and any adapted assets.

## Side-view contract

Start with the receiving game's real gameplay camera, visible ground baseline and actor scale. For a side-view game, author screen height along world Y and bind the film, drop positions and visible collider to XY. Depth may drive pressure, neighbour searches and fluid transport inside the solver. The draw reads XY and uses sorting layers for composition.

Read a side water surface as a horizontal waterline that changes height, with tint and attenuation below it. Reduce a shallow field across its depth into a horizontal height profile. Follow crests moving along X and check that the film stays at the same height when a source moves along Z. A bank, floor or water surface should meet the character's feet at the receiver's actual baseline. Use silhouettes, moving strokes and scene transmission from the 2D renderer. Check detached spray by its original contact and velocity in the same plane.

For an obstacle that should read as solid in profile, align its sprite and contact boundary. Match the blocker to the mixer radius, including the soft visible edge. A transparent curtain can deliberately sit in front of a recipient and refract its colors. Inspect that layering on the actual target. When borrowing one of the [water surface studies](flow-sky-2d.md#pick-a-subject), check that subject’s original camera. For a side-scrolling receiver, transfer a wake or angled splash into the horizontal waterline and verify its contacts through the side camera. Use the [native side-view comparison](#reproduce-twice-from-the-installed-skill) to distinguish physical motion from a viewpoint issue.

For a continuously filled river, a wetting and drying bank, or water sloshing between walls, [author a channel from its boundary and physical inputs](channel-water.md#author-another-water-body).

## Choose and combine

| Starting recipe | Input and response | What to follow in motion |
|---|---|---|
| PlanarRipples | A local impulse applied twice to a shallow surface | The first crest leaves its origin before the second enters. The packets travel and interfere. |
| FallingMass | A compact three-dimensional parcel cloud released under gravity | Volume remains coherent in free flight. The footprint widens when the body lands. |
| FreeJet | A narrow continuous inlet with forward momentum | The jet arches before its first floor impact sends a wave across the surface. |
| RockImpact | The FreeJet inlet with the spherical boundary enabled | At the same seed and time, the incoming water matches FreeJet up to contact and then diverts around the solid. |
| OpposedJets | Two facing inlets in one pressure field | Opposite momenta meet and the outgoing water turns at their contact. |
| Waterfall | A broad sheet fed from above a solid | The leading sheet descends, splits at the boundary and feeds the shallow surface below. |
| Vortex | Two unequal tangential inlets, inward transport and a central drain | Track the moving tongue along its open spiral and into the shrinking core. |

Duplicate one recipe. Set **Feed**, **Origin**, **Velocity**, **Strength** and **Feed Duration**. Independently enable **Surface Waves**, **Solid Obstacle** or **Spray** in **Responses**. Set **Gravity**, **Pressure**, **Swirl** and **Duration** for the gesture. For a jet deflecting off a moving target, start with FreeJet, enable Solid Obstacle and set **Obstacle Anchor** and the recipe's local sphere radius. For a waterfall feeding a quiet pool, retain Surface Waves and reduce spray as the brief requires.

The solver advances 384 XYZ parcels at 90 Hz. Its shallow field spans six metres in X and 3.2 in Z at unit scale. The side-view film covers six metres in X and 4.18 in Y. A 128 × 1 texture supplies the visible waterline. The solver's transverse state still transfers impact momentum to the receiving field. Separate instances own separate simulation states. OpposedJets supplies two interacting streams in one state. The package supports the floor and a spherical solid. Other boundaries require their own contact implementation.

## Author a water effect from parameters

Use [the water composer](../scripts/compose_water.py) after installing the template. A parcel profile creates a game-owned recipe and a bound prefab with stable identities. The [channel profiles](channel-water.md#author-another-water-body) create variants with their bed and boundary overrides. Keep the effect name with its brief and seed so a fresh receiver can generate it again.

```sh
python3 -B "<skill>/scripts/compose_water.py" --project "/path/to/MyGame" --template Assets/Effects/Water --destination Assets/GameWater --name RainOnPool --profile rain --count 70 --span 4.2
```

The gallery's [five-metre side-view cloudburst](wide-cloudburst.md) uses 160 drops and a 0.035 s exposure. Its fixed camera shows the whole fall and the receiving waterline. Use the named setup and same-clock impact control when revising that shot.

Use `--profile drip` for a point-fed leak and `--profile fountain` for an upward jet. The [three-inlet motion study](../assets/drop-feed-study.gif) shows falling, releasing from a ledge, and rising into an arc. The [native inlet film](../assets/water-inlets.mp4) plays the authored prefabs together. Wind-leaning rain distributes its individual birth times and origins across the source span. A point inlet gathers a hanging bead, releases one parcel under gravity, and transfers landing momentum to the same water surface. A fountain uses a narrow ballistic nozzle just above the surface. Its positive vertical velocity falls to zero at the apex before gravity returns the stream to the pool. Check the change in vertical velocity on either side of the apex. For a source conversion, trace the original inlet, velocity, contact event and wet-surface response in the local editable reference before mapping them to these controls.

The composer also accepts `ripple`, `mass`, `jet`, `impact`, `opposed`, `waterfall`, `vortex`, `needle`, `curtain` and `falls`. Select a starting form and override gravity, strength, feed time or cast duration as required. Use `--span` and integer `--count` for rain and drips. Set the game-specific position and trigger on the resulting prefab. For the three authored airborne inlets, use `--case inlets --preview --video` with the replay runner. It generates each recipe and prefab independently at both receiving asset paths and checks the falling trajectory or apex, impact time, wave-off response, seed variation and retirement. Compare each unimpeded tenth of a second with the gravity and drag law using the individual droplet’s measured starting velocity.

## Bind the rendering and trigger

The body and waterline draws share the [surface Shader Graph](../assets/fluid-mixer/FluidSurface.shadergraph). Its live thickness field and transported detail drive moving outlines and strokes. The side waterline uses the physical height and velocity profile. Both draws use the resulting slope for local refraction and colour reversal. The [spray VFX Graph](../assets/fluid-mixer/FluidSpray.vfx) reads the same parcel state and uses an editable droplet Shader Graph.

For same-frame refraction in URP Renderer 2D, enable **Camera Sorting Layer Texture** on the receiving Renderer 2D Data. Set its **Foremost Sorting Layer** to the last background/character layer that the water should bend. Put **Water Sorting Layer** on the prefab instance on a later project layer. With the field empty, the renderers keep their own sorting assignments. Check the full effect against a detailed moving background. Turn refraction and colour reversal down separately on a material copy to verify the wet region. The volume and spray still have their own shading on a camera without a valid colour capture.

Use **Play On Enable** for a preview, or turn it off and call the controller from a real gameplay trigger. The public runtime namespace is `Qin.UnityEffects.Fluids`.

```csharp
mixer.SetRecipe(recipe);
mixer.SetObstacleAnchor(target);
mixer.BeginCast(seed);
// For a game-owned timeline, sample elapsed seconds with mixer.SetCastTime(seconds).
// At interruption, close admission and fade the current water.
mixer.EndCast();
```

## 2D application replays

| Application | Use the installed Prefabs | Motion and control |
|---|---|---|
| Water needle into a curtain | `Vortex` scaled at the source, then `WaterNeedle2D` and `WaterCurtain2D` | Gather briefly, travel as a narrow seeded jet, and start water at a real 2D hit. Hold for 0.50 seconds after impact, guide the sides together, then release fragments into runoff. The same launch with the collider disabled must travel without summoning the curtain. [Motion study](../assets/fluid-curtain-study.gif) · [Native playback](../assets/fluid-curtain.mp4) |
| Continuous scene waterfall | `ContinuousWaterfall` | A broad inlet stretches downward under gravity, divides around the rock and feeds a receiving pool. Disable `Surface Waves` for the isolated pool control. Keep the inlet open beyond the finite Waterfall preset's duration, then stop it and watch the upper sheet drain before the pool settles. [Motion study](../assets/fluid-waterfall-study.gif) · [Native playback](../assets/fluid-waterfall.mp4) |

For the attack, attach the small gather to the muzzle and release the needle from the confirmed fire event. Start the curtain on the first swept 2D hit and anchor it to the confirmed recipient. **Curtain Hold** is measured from this hit. The supplied hold is 0.50 seconds. The needle guides a narrow ballistic body through the flight section. The standing film spans a progressively supported arch, refracts the scene and converges under changing support. Separate parcels detach, inherit momentum, fall and disturb the floor. Bind gameplay damage and the second hit in the ability owner. Check the miss at the same muzzle, aim and cast clock.

For a scene, duplicate `ContinuousWaterfall` and keep **Continuous Feed** enabled on the Waterfall inlet. Position the effect's receiving plane at the pool and bind **Obstacle Anchor** to the visible rock. The stable main sheet uses a gravity-derived transport ribbon and deflection around the projected sphere. Its folds use periodic phases, which cross their phase boundary during the 7.4-second test. Live parcels supply breakup, spray and the actual basin impulses. An aged parcel leaves through a smooth local envelope. Its slot can then accept new water without resetting the waves or neighbouring water. Use `EndCast()` to close admission and allow the existing water to drain. The supplied preset retains the tail for about two seconds. Inspect upper-sheet motion, downstream response, and dry/active appearance through the same camera.

Use a detailed receiving backdrop to check refraction and local colour reversal independently. A smooth, wet silhouette and a quiet, dry test frame are part of both receiver checks. Avoid looping the finite waterfall asset for a persistent emitter.

## Verify resource reuse across casts

Use the installed `RockImpact` prefab when checking repeated water hits. The enabled controller keeps its solver between casts. When a cast reaches `Recycled`, it can start another one. Disabling the owner releases the solver resources. Give overlapping effects independent state while both are active.

Run the [water replay](../scripts/replay_fluids.py) from the tagged workspace with the same Editor and task Cache used for the other water cases.

```text
python3 -B "<skill>/scripts/replay_fluids.py" --editor "<Unity 6000.6.7f1 Editor>" --case reuse --work "<task-run>/water-reuse"
```

Read `reuse` in `FluidVerification.json`. Four seeded casts run on an enabled controller. A control disables and re-enables its GameObject between casts. The replay counts distinct solver instances, particle buffers and film textures, compares the parcel and wave data at the same instant, and checks idle solver steps and final release. A separate overlapping cast tests whether retiring a peer disturbs the survivor. A device frame-time claim needs a Player capture under the game's actual cast frequency and peak overlap.

## Reproduce twice from the installed Skill

Run the [replay command](../scripts/replay_fluids.py) from the tagged workspace with a new output directory inside it. It only sets up its own two blank receivers. It invokes the registered Python launcher selected with `--launcher` (Unity Code by default) in graphics-enabled batch mode and installs the same template at two different Assets paths. Both receivers use procedural lighting and their own 2D colour capture. Use `--case all` for the gallery, both applications, four channel variants and three airborne inlets, or select `--case curtain` or `--case waterfall` to replay one application. Python's standard library suffices for the tests. Add Pillow for the optional GIF and install ffmpeg on PATH for the 30 fps MP4.

```sh
python3 -B "<skill>/scripts/replay_fluids.py" --editor "/path/to/Unity.app" --work "/path/to/task/Cache/temp-run/fluids" --case all --preview --video
```

With `--video`, open `Subjects/<capture name>.mp4` for an individual case in its original framing and at its recorded 30 fps. The `subjectVideos` field in `FluidVerification.json` maps each verified capture to its film. A complete run exports 16 individually playable films.

The default seed is 29411. Each gallery recipe records 84 frames at 30 fps. The attack records 92 frames and the falls record 292, including 7.4 seconds of open supply and the closing tail. Compare both receivers' native images and GPU states, with one physical term disabled at a time. Each run also checks held time, another seed, same-instance recast, camera clearance after normal end and interruption, and the optical controls. `FluidVerification.json` records the graphics backend, packages, input hashes, matched frames and measured motion. `FluidMixer.gif` is built from the actual captured frames. Use `captures/<gallery-recipe>/frames` or `captures/<application>/normal` in either receiver for full-resolution review. With the default seed, requesting either preview also compares the wet silhouette against five frozen reference frames per recipe. The [reference sheet](../assets/fluid-silhouettes.png) stores the side-view wet coverage. The native depth control moves the falling water by 0.52 metres along Z while requiring identical XY state and rendered pixels. The horizontal ripple must widen while staying near its original waterline. The report gives the intersection-over-union score for every comparison. Each must reach 0.85. Other seeds keep the physical checks and compare the two independent receivers. Inspect the recorded motion at normal speed for artistic approval.

For a material hash mismatch after clean import, compare the serialized material and its URP version subasset. Import an authored material in the pinned editor and ship that canonical serialization with its GUID. The two receivers must then agree with the release manifest after import. If the native frame reads as a tabletop scene, check for depth added to screen Y, an overhead pool ellipse, or spherical lighting on a flat blocker. Check the target's feet and waterline at the same clock. A dense short-range nozzle can push the projectile into a visible vertical fan. Check the needle's aspect before contact and keep that flight ballistic. A loose continuous waterfall often breaks into disconnected blobs near the lip. Use a gravity-derived thin lead film, then test that the lower pool still depends on actual impacts. Check the steady inlet across the old cast end and follow the water after valve closure. For a pooled recast discrepancy, sample the fixed time, yield one player frame, sample the same time again and read back the GPU state. Use the same sampling boundary for the original cast and the recast.

When adapting the look, use a compact prepacked body for free fall, retain inlet asymmetry for a visible vortex, and profile the pressure spike at first contact under representative overlap. [Water construction and dense contact](graph-and-shader.md#compose-fluid-from-a-source-moving-body-and-responses)
