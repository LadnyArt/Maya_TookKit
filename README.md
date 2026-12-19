# Maya ToolKit

A lightweight, dockable rigging toolkit for Autodesk Maya built entirely with native Python (`maya.cmds` and `maya.api.OpenMaya`)—no external dependencies required.

## Included Tools

### 1. Rigging Toolbox (`rigging_toolbox.py`)
A 10-tab dockable `workspaceControl` for day-to-day rigging tasks:
* **Controls:** Spawn 14 industry-standard NURBS control shapes at origin with automatic `_offset` groups.
* **Color:** 30-swatch Maya drawing override palette with shape-node override and display type toggles.
* **Curves:** Scale, rotate 90°, mirror CVs around pivot without dirtying transforms, plus shape combine/replace.
* **Lock/Hide:** One-click presets (including `Scale + Visibility`), per-channel toggles, and Unlock All.
* **Match:** Match transforms/pivots, zero-out offset groups, snap parent offset to target, freeze, and delete history.
* **SDK:** Streamlined Driver/Driven loader, linear tangent toggle, multi-attribute keying, and clean connection breaking.
* **Constraints:** Parent, Point, Orient, Scale, Aim, and Parent+Scale with Maintain Offset toggle and batch delete.
* **Joints:** Create joint at selection center, select hierarchy, toggle LRA, zero joint orient, and scale radius.
* **Rename:** Batch Search & Replace, Prefix, Suffix, and sequential Rename & Number with padding.
* **Skin:** Bind (selected joints or hierarchy), copy/mirror weights, prune small weights, remove unused influences, and Paint Weights shortcut.

### 2. Rigging Toolbox: Advanced (`rigging_adv_toolbox.py`)
A 4-tab dockable `workspaceControl` for math, placement, and export prep:
* **Math / Place:** Joint at exact vertex/edge/face center, zero-pop Auto Pole Vector locator, midpoint nodes, `distanceBetween`, and `curveInfo`.
* **Curves / Pin:** Evenly spaced joints along a curve, curve from joint chain, and zero-pop `uvPin` surface attachment.
* **Matrix / Nodes:** `multMatrix` → `decomposeMatrix` parent constraints, `blendColors` FK/IK wiring, and locked Channel Box attribute separators.
* **Audit / Export:** Batch `segmentScaleCompensate` toggle for Unreal/Unity export, dirty joint finder, control pose reset, and unknown node/plugin cleanup.

## Installation

1. Copy `rigging_toolbox.py`, `rigging_adv_toolbox.py`, and `userSetup.py` into your Maya scripts folder:
   * **Windows:** `Documents/maya/<version>/scripts/`
   * *(If you already have a `userSetup.py`, append the contents of this one to the bottom of your existing file.)*
2. Restart Maya. A **Rigging Tools** menu will automatically appear in the top menu bar.
3. Drag either window's title bar to dock it next to the Channel Box or Attribute Editor.

## Credits & Acknowledgments

* **Rename Tab:** Ported to `maya.cmds` from [**Comet Rename Plus+**](https://guywolfus.gumroad.com/l/CometRenamePlus) by **GuyWolfus**, a Python adaptation of the original **Comet Rename** MEL script by **Michael B. Comet**.
* **Color Tab:** Ported to Python from [**sasDrawOverride v1.1**](https://gist.github.com/taozenforce/b9e032da6b7d3e58d063) by **Sergio Sykes**.

## License

MIT License
