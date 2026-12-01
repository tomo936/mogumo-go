# Avatar pipeline research and revised pipeline (2026-12-01)

Status: proposal for the owner. Does not replace `avatar-character-pipeline.md` until approved.
Owner's target feel (質感): ふんわり (soft, fluffy, plush).

## 0. Honest note on sources
Searches found good material on the general stylized pipeline and on three.js toon materials. They found little on AI-image-to-3D cleanup, flat-color material ID workflows and 8-angle overlay QA. Where no source exists, the item below is marked "our rule" (engineering judgment, not a cited practice).

## 1. What professionals do (with sources)
- Stylized character pipeline: concept -> blockout (silhouette and proportions first) -> sculpt (A-pose to help rigging) -> retopology -> UV -> hand-painted texture -> rig -> presentation passes (turnaround, clay, wireframe, turntable).
  - https://studio.blender.org/training/stylized-character-workflow/
  - https://80.lv/articles/001agt-stylized-character-art-workflow-from-blockout-to-render
  - https://sketchfab.com/blogs/community/game-studio-spotlight-kinship-entertainment/
  - https://polycount.com/discussion/239016/stylized-3d-character-pipeline-zbrush-sculpt-to-real-time
  - https://80.lv/articles/modeling-and-texturing-an-interesting-hand-painted-game-ready-3d-character/
- Dependencies are strictly downstream: texture waits on UV, UV waits on retopo, so a late shape change wastes days (Tripo case study https://www.tripo3d.ai/blog/game-industry-character-workflow). Lesson: fix shape and parts list BEFORE texturing.
- Hunyuan3D makes a bare mesh first and the texture second, from normal and position maps; the shape stage and the texture stage are separate (https://arxiv.org/html/2501.12202v3). The generated shape is a base, not a final asset. Check non-manifold edges, self-intersections, thin surfaces, poles and density spikes before using it (https://www.seeles.ai/features/tools/3d-asset-topology-diagnosis-after-hunyuan3d, low authority, generic).
- Model-sheet turnarounds are the shared reference to keep a character "on-model"; drawn sheets are not orthographically exact, so overlay checks need tolerance (https://en.wikipedia.org/wiki/Model_sheet, https://www.3daistudio.com/templates/character-turnaround-sheet). General 3D QA covers poly count, textures, scale, pivots, export (https://www.tripo3d.ai/blog/3d-character-checklist).
- Baking: vertex colors can be baked to an image texture by Diffuse bake with only Color contribution; use an Attribute node (not the new "Vertex Color | Color" node, which failed to bake in a Blender bug report) (https://www.katsbits.com/codex/?p=10165, https://projects.blender.org/blender/blender/issues/74459). Blender Studio course covers texture painting on a unwrapped mesh (https://studio.blender.org/training/stylized-character-workflow/).
- Fur and fuzz in real time: shell texturing (stacked offset copies), fresnel "fuzzy" rim, and mobile alternatives such as textured offset surfaces. Shells have heavy overdraw and show layers at silhouette edges; few games use fins and shells.
  - https://stan4dbunny.github.io/Shell-Texturing
  - https://history.siggraph.org/wp-content/uploads/2022/10/2015-Poster-34-Jiao_Dynamic-Fur-on-Mobile-using-Textured-Offset-Surfaces.pdf
  - https://github.com/hecomi/UnityFurURP (MIT, reference for shell + rim)
  - https://godotshaders.com/shader/fur-grass-with-shell-texturing/
  - https://catachrism.artstation.com/projects/Nxl5Q5
- three.js toon: `MeshToonMaterial.gradientMap` must use NearestFilter; ramp steps control hardness (more or smoother steps = softer). Normal maps via `normalMap`/`normalScale`. https://threejs.org/docs/pages/MeshToonMaterial.html , https://discourse.threejs.org/t/weird-toon-shading-with-textures/68694 , https://discourse.threejs.org/t/meshtoonmaterial-shading-contrast/21260

## 2. Root causes of our four defects (our diagnosis)
| Defect | Root cause | Fix in this doc |
|---|---|---|
| Backpack smear | Projecting a flat drawing onto generated geometry whose shape differs from the drawing, so small parts (clasp, pockets) get stretched color | Parts are modeled by hand with their own material or UV islands; no projection onto small parts (section 4) |
| Face bumps | Generator reproduced face shading from the drawing as geometry | Erase face at input; face area replaced by a smooth head plus a flat face decal (already our rule) |
| Arm spread unnatural | Generator copied the drawing pose, never compared to a natural A-pose | Pose is in the parts list as an angle (e.g. arms 30-40 degrees from torso) and checked by number and image |
| Messy cookie | Generated blob held in hand | Held items are always hand-modeled (section 4) |
Common cause: the checks were run after building, from the front, and nothing was written before building. So: design gate first, parts list, multi-angle QA.

## 3. Revised pipeline

```
A. Model sheet intake and parts list (design gate, no building)
B. Generate body base only (Hunyuan3D, face erased from input)
C. Clean the base (Blender): remesh/decimate, smooth, fix pose, cut off areas to be replaced
D. Model the hand-made parts (accessories, held items, eyes, mouth, nose etc.)
E. Color (no projection on small parts) -> bake to ONE atlas
F. Rig and motions (existing scripts)
G. Material look (section 6) and size budget
H. QA gate (section 5) -> only then show the owner
```
Rule: any failure goes back to the earliest step that caused it (existing principle 3). Max 2 retries on the same spot, then report.

### 3.1 Part ownership (what comes from the generator and what is hand-made)
| Part | Source | Reason |
|---|---|---|
| Head and body base, limbs, ears, tail (large soft shapes) | Generator, then cleaned | Organic large volumes are what the generator is good at |
| Hair/fur mass | Generator base; if the silhouette has fine clumps, remodel simple tufts | Clean low-poly clumps read better than noisy geometry |
| Backpack, bag, straps, clasps, pockets, buckles | Hand-modeled (Blender primitives, bevel) | Hard-surface; generator smears and distorts |
| Held items (cookie, etc.) | Hand-modeled | Needs clean shape and defined hand contact |
| Clothes with seams, collars, scarves, hats | Generator base only if simple; otherwise hand-modeled shells | Decide in parts list |
| Eyes, eyelids, mouth, nose, cheeks, brows | Hand-made (flat decal on a smooth head, or small meshes for eyes/nose) | Defect-free, sharp, animatable |
| Shoes, gloves/mittens | Generator base allowed if clean; else hand-modeled | Judge per parts list |
| Skeleton, weights | Scripts (rig.py, etc.) | Fixed already |

### 3.2 Color per part (no projection smear)
Principle: projection is allowed ONLY on large smooth organic parts viewed mostly from one side and only after the color is flattened. Small or hard parts never get projection.
| Part type | Coloring method | Why it cannot smear |
|---|---|---|
| Large organic base (body, head, ears, limbs) | Flat base color from the parts list hex per region (vertex group / material ID), then optional gentle shading detail (belly, cheeks, muzzle patch) painted in Blender texture paint or from a low-res blurred reference projection with edges feathered | Region colors are defined by group, not by image pixels |
| Hand-modeled hard parts (backpack, clasps, pockets, buckles, cookie) | Own material slot with flat hex (cookie: dough hex, chip hex as separate faces); detail by geometry (bevels, inset), not by painted pixels | No texture projection at all |
| Face (eyes, mouth, cheeks) | Decals/UV islands drawn cleanly (cut from drawing at high res or redrawn as vector) mapped to a dedicated flat-ish UV island | One island, no stretching; checked in UV preview |
| Stripes, prints on clothing | Painted on an unwrapped UV island in Blender texture paint, or a small decal mesh | Unwrapped, so no stretch |
Implementation: material IDs/vertex groups -> color attribute -> bake Diffuse (Color only) into one atlas (e.g. 1024 or 2048 px) to keep a single material; or keep a few flat-color material slots when part count is small. Check the UV checker texture for stretch before bake. (Bake method: katsbits and Blender issue links above.)

### 3.3 Design gate (Step A) before building
Output: `art/characters/<id>/design/parts.md` (one table) plus one reference sheet image. The owner or tester reviews it before B starts. Cost: text only, no GPU.

Table columns: part | where seen (views) | shape (primitive and size relative to head height) | color hex (sampled from the sheet, listed) | made by (generator / Blender hand model / decal) | motion (rigid to bone X / skinned / none) | risk and how to avoid.

Also on the sheet, written as numbers:
1. Overall proportions: head:body ratio, total height = 1.0, limb lengths.
2. Pose: arm angle from torso (natural A-pose target, e.g. 30 to 40 degrees), elbow bend, palm direction (palms toward the thigh), leg spread, feet direction.
3. Held item: which hand, grip, contact points, size.
4. Back, side, front consistency: list every feature visible from only one view (e.g. backpack clasp is only on the back drawing) and what is assumed for the unseen views. Missing info is flagged as a question for the owner, not guessed.
5. Triangle budget per part (total about 20k): body base 12k, head extras 3k, accessories 3k, face 1k, spare 1k.
6. Palette: max 8 to 10 hex colors, each with a name.
Problems this catches: unseen back/side, contradictory drawings, ambiguous parts, parts too small for the budget, held item unclear, pose conflicting with motions.

## 4. Gate before the owner sees anything (QA)
Run by a different agent (tester-style, reads images, does not edit). The builder never self-approves. Output is a contact sheet and a pass/fail list.

### 4.1 Fixed renders (script `qa_render.py`, same camera every time)
- 8 turntable angles at 45 degree steps (0, 45, ... 315), full body, neutral light, flat grey background, orthographic-like (long lens). Plus the app's real view: 3/4 from above (the angle the map shows), at three distances including the small 16 px size.
- Close-ups, each at 2 angles: face (front, 3/4), backpack (back, side), held item (front, top), hands (palms), feet/shoes, ears/tail root, hair/fur top.
- Rest pose plus extremes: idle, walk mid-stride, run mid-stride, happy; render frames at extremes of arm and leg swing.
- Wireframe view of the whole and of the face and backpack; UV checker view; flat-color (no light) view.
- Normals check (backface orange) view: no flipped faces or holes.

### 4.2 Side by side with the drawings
- One image per angle: left = the model sheet drawing (front, side, back; for 3/4 angles the nearest drawing), right = render at the same scale, same framing, and a third panel with a semi-transparent silhouette overlay (render at 50 percent over the drawing). Accept silhouette mismatch only within a stated tolerance (our rule: key landmarks such as shoulder, elbow, hand, knee, ear tip within about 5 percent of height; drawings are not exact, so do not chase pixels).
- Palette check: sample 10 points per part in render (flat view) and compare hex to the parts list (delta within a set tolerance).
- Parts checklist: every row in parts.md is visible in the correct view and no extra part exists.

### 4.3 Defect checklist (all must be "no")
Body: face bumps or dents; ridges at seams; stretched color; color bleeding across part borders; patches of a wrong color; holes; flipped normals; z-fighting; thin shells; floating pieces; asymmetry that is not in the drawing.
Pose: arms or legs more than the target angle; palms facing wrong; elbows or knees bent unnaturally; hands inside the body; shoulders too high or narrow; feet turned.
Accessories: backpack straps pass over the body naturally and do not sink into it; clasps, pockets and decorations crisp and readable from the intended angle; held item shape reads clearly from 3 angles and the hand wraps it (no clipping, no floating); item scale is right to the sheet.
Face: eyes symmetric, clean, no shadow from bumps; mouth and cheek decals crisp; face readable at small size.
Animation: no pops between idle/walk/run; no clipping of straps and ears while moving; no shaking of rigid parts.
Technical: triangles about 20k or less, file size within budget, one material (or few), textures power-of-two.
Decision: any "yes" -> back to the cause step; show the owner only a full pass, with the contact sheet attached and every item answered.

## 5. Texture feel (質感): ふんわり options in three.js, free and mobile-friendly
Goal: soft, fluffy, plush on a ~20k-triangle model, iPhone, together with the map, buildings and clouds.

| Option | What it does | Cost (iPhone) | Notes |
|---|---|---|---|
| A. Soft toon ramp (MeshToonMaterial `gradientMap`, smooth 3 to 4 band ramp, NearestFilter) | Flat, storybook shading with gentle step | Very low (one extra tiny texture) | The base of the look; more bands and brighter shadow color = softer |
| B. Soft light wrap (half-Lambert) + colored shadow tint | Shadows are warm pastel instead of dark; reads fluffy | Very low (a few shader lines with `onBeforeCompile`) | Our rule: avoid pure black shadows; shadow color = base color shifted toward pink or warm |
| C. Fuzzy fresnel rim (`onBeforeCompile`: add `pow(1 - dot(N, V), p)` as a soft light-colored glow on edges) | Soft halo on silhouette, like fuzz catching light | Very low | Fur-like "peach fuzz" look; this is the cheapest convincing fluff trick (source above: fuzzy shading is a fresnel falloff outline) |
| D. Fine fur noise normal map or detail texture (tiled, 256 px, `normalScale` low) | Tiny fuzzy surface breakup in light | Low (1 small texture, 1 extra sample) | Keep subtle; combine with ramp so it does not turn noisy at 16 px size |
| E. Low-poly tufts (hand-modeled cards/clumps at ears, tail, chest, hair) | Soft silhouette with clumps | Low to medium (a few k triangles) | Cheap and robust; good for the silhouette where fresnel cannot help |
| F. Shell fur (stacked offset copies, 4 to 8 shells) | True fuzzy volume | High: overdraw x shell count; layers visible at silhouettes; skinned shells multiply vertex cost | Only on small areas (head or tail) and only at close distance; drop at LOD far. Likely too heavy on a map scene. |
| G. Fins + shells, strand fur | Highest fidelity | Too high | Not for this app |
| H. Outline (inverted hull) | Cartoon line | Medium (doubles mesh draw) | Not needed for fluffy feel; skip or very thin |

Recommendation (one choice): A + B + C + D, plus E where the drawing has tufts. That is one `MeshToonMaterial` with a 4-step soft ramp, a warm shadow tint, a fuzzy fresnel rim injected by `onBeforeCompile`, and a subtle tiled fur normal map. It adds about one small texture and a few shader lines, no extra geometry passes, so cost is near zero. Shell fur (F) is optional later and only for the head, after measuring frame time on an iPhone.
Cost measurement rule: take before/after numbers (frame time on the map scene, draw calls, file size) as already required.
Quick comparison before committing: render the recommended material and 2 variants (rim strength, ramp softness) on the same model in a test page, show the owner 3 images in one sheet, ask which one.

## 6. Token-saving workflow
Where tokens went (from our own 2026-11-30 analysis): long leader context re-read on every call, and rework. So:
1. Front-load decisions: parts.md (3.3) is written once and approved; builders read only parts.md and the one reference sheet, not the whole history.
2. Scripts, not chat: `qa_render.py` produces the fixed contact sheets; images are cropped and downscaled (about 1024 px per sheet, 4 to 8 views per sheet) so one image read covers many angles. One image, not 30.
3. Numeric pre-checks first (tri count, bounding boxes, joint angles, palette delta); only look at images when numbers pass. Look at a defect list result file, not the whole log.
4. Local image generation and Blender run locally and cost no tokens; do heavy loops there. Report only a short result (pass/fail table plus paths).
5. Separate contexts: the builder (fresh subagent, gets parts.md and paths only) and the checker (a different fresh subagent, gets only parts.md, drawings, and the contact sheet, and edits nothing). The leader reads only the checker's table.
6. Cap retries: same spot max 2, then go back one step or report. Prevents long rework loops.
7. Re-use per kind: store the Blender part library (backpack, buckle, pocket, cookie, eyes) in `art/characters/_parts/` and reuse across characters; each new character mostly assembles parts.
8. Do not paste long logs into chat; write them to files and cite the path.

## 7. Suggested first test
Pick the next character (e.g. 06 purin-shiba): do Step A only, show the owner the parts table and the pose numbers for approval; then build; then run 4.x gate; compare the effort and the number of defects found by the owner with the kuma run.

## 追記（2026-12-01、くま・しばで 2 回続けて出た不具合）
- ベルト・ひも・引き手の端は、必ず半円で丸く閉じ、どこかの面に当たって終わる形で作る。面の外に細い三角や棒が出ていないかを、斜め後ろ・横の拡大で必ず見る（くまの肩ひも、しばのリュック上の角・腰ベルト・引き手）。
- 生成の形の上に塗る色の境（カラメルなど）は、ふちを曲線で作った部品にする（形の三角の並びで切ると、ぎざぎざと島が出る）。
