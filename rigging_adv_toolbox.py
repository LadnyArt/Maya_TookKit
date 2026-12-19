import math
import maya.cmds as cmds
import maya.api.OpenMaya as om

WORKSPACE_NAME = "riggingAdvToolboxWorkspaceControl"

# Subtle UI palette (R, G, B)
BG_BANNER = (0.20, 0.20, 0.22)
BG_PRIMARY = (0.24, 0.38, 0.52)
BG_DANGER = (0.48, 0.24, 0.24)
BG_ACCENT = (0.28, 0.34, 0.30)


def add_tab_banner(text):
    cmds.text(label=f"  {text}", align="left", height=24, backgroundColor=BG_BANNER)


# =========================================================
# TAB 1: MATH & PLACEMENT
# =========================================================


def joint_at_vertex_center(*args):
    """Create a joint at the exact world-space average of selected verts/edges/faces."""
    sel = cmds.ls(selection=True, flatten=True) or []
    if not sel:
        cmds.warning("Select vertices, edges, or faces first.")
        return

    verts = cmds.polyListComponentConversion(sel, toVertex=True)
    verts = cmds.ls(verts, flatten=True) or []
    if not verts:
        cmds.warning("Selection contains no polygon vertices.")
        return

    cmds.undoInfo(openChunk=True, chunkName="jointAtVertexCenter")
    try:
        sx = sy = sz = 0.0
        for v in verts:
            x, y, z = cmds.pointPosition(v, world=True)
            sx += x
            sy += y
            sz += z
        n = float(len(verts))
        center = (sx / n, sy / n, sz / n)

        cmds.select(clear=True)
        jnt = cmds.joint(position=center, name="center_JNT")
        cmds.select(jnt, replace=True)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="jointAtVertexCenter")


def auto_pole_vector(mult_field):
    """Select 3 joints (start -> mid -> end) to place a zero-pop pole vector locator."""
    sel = cmds.ls(selection=True, long=True) or []
    if len(sel) != 3:
        cmds.warning("Select exactly 3 joints in order: Start -> Mid -> End.")
        return

    mult = cmds.floatField(mult_field, q=True, value=True)

    p1 = om.MVector(cmds.xform(sel[0], q=True, ws=True, t=True))
    p2 = om.MVector(cmds.xform(sel[1], q=True, ws=True, t=True))
    p3 = om.MVector(cmds.xform(sel[2], q=True, ws=True, t=True))

    mid_line = (p1 + p3) * 0.5
    pv_dir = p2 - mid_line
    if pv_dir.length() < 1e-5:
        cmds.warning("Joints are completely straight—add a slight preferred bend first.")
        return

    chain_len = (p2 - p1).length() + (p3 - p2).length()
    pv_pos = p2 + pv_dir.normal() * (chain_len * 0.5 * mult)

    cmds.undoInfo(openChunk=True, chunkName="autoPoleVector")
    try:
        loc = cmds.spaceLocator(name="poleVector_LOC")[0]
        cmds.xform(loc, ws=True, t=(pv_pos.x, pv_pos.y, pv_pos.z))
        cmds.select(loc, replace=True)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="autoPoleVector")


def midpoint_node(as_joint=False):
    """Create a locator or joint at the average world pivot of 2+ selected objects."""
    sel = cmds.ls(selection=True, long=True) or []
    if len(sel) < 2:
        cmds.warning("Select at least two objects.")
        return

    cmds.undoInfo(openChunk=True, chunkName="midpointNode")
    try:
        sx = sy = sz = 0.0
        for obj in sel:
            x, y, z = cmds.xform(obj, q=True, ws=True, rp=True)
            sx += x
            sy += y
            sz += z
        n = float(len(sel))
        pos = (sx / n, sy / n, sz / n)

        cmds.select(clear=True)
        if as_joint:
            node = cmds.joint(position=pos, name="midpoint_JNT")
        else:
            node = cmds.spaceLocator(name="midpoint_LOC")[0]
            cmds.xform(node, ws=True, t=pos)
        cmds.select(node, replace=True)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="midpointNode")


def create_distance_node(*args):
    """Wire a world-space distanceBetween node between 2 selected transforms."""
    sel = cmds.ls(selection=True, long=True) or []
    if len(sel) != 2:
        cmds.warning("Select exactly 2 objects.")
        return

    cmds.undoInfo(openChunk=True, chunkName="createDistanceNode")
    try:
        s1 = sel[0].split("|")[-1]
        s2 = sel[1].split("|")[-1]
        dist = cmds.createNode("distanceBetween", name=f"{s1}_to_{s2}_DIST")
        cmds.connectAttr(f"{sel[0]}.worldMatrix[0]", f"{dist}.inMatrix1", force=True)
        cmds.connectAttr(f"{sel[1]}.worldMatrix[0]", f"{dist}.inMatrix2", force=True)
        val = cmds.getAttr(f"{dist}.distance")
        print(f"// Created {dist} (current distance: {val:.4f})")
        cmds.select(dist, replace=True)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="createDistanceNode")


def create_arc_length_node(*args):
    """Create a curveInfo node for each selected NURBS curve."""
    sel = cmds.ls(selection=True, long=True) or []
    if not sel:
        cmds.warning("Select one or more NURBS curves.")
        return

    cmds.undoInfo(openChunk=True, chunkName="createArcLengthNode")
    try:
        created = []
        for obj in sel:
            shapes = cmds.listRelatives(obj, shapes=True, fullPath=True, type="nurbsCurve") or []
            if not shapes:
                continue
            short = obj.split("|")[-1]
            info = cmds.createNode("curveInfo", name=f"{short}_CINFO")
            cmds.connectAttr(f"{shapes[0]}.worldSpace[0]", f"{info}.inputCurve", force=True)
            arc_len = cmds.getAttr(f"{info}.arcLength")
            print(f"// Created {info} (arcLength: {arc_len:.4f})")
            created.append(info)
        if created:
            cmds.select(created, replace=True)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="createArcLengthNode")


# =========================================================
# TAB 2: CURVES & SURFACES
# =========================================================


def joints_along_curve(count_field):
    """Spawn N evenly spaced joints along the selected NURBS curve."""
    sel = cmds.ls(selection=True, long=True) or []
    if not sel:
        cmds.warning("Select a NURBS curve first.")
        return

    shapes = cmds.listRelatives(sel[0], shapes=True, fullPath=True, type="nurbsCurve") or []
    if not shapes:
        cmds.warning("Selected object is not a NURBS curve.")
        return

    count = cmds.intField(count_field, q=True, value=True)
    if count < 2:
        cmds.warning("Joint count must be at least 2.")
        return

    crv = sel[0]
    short = crv.split("|")[-1]

    cmds.undoInfo(openChunk=True, chunkName="jointsAlongCurve")
    try:
        cmds.select(clear=True)
        jnts = []
        for i in range(count):
            u = i / float(count - 1)
            pos = cmds.pointOnCurve(crv, pr=u, top=True, p=True)
            jnt = cmds.joint(position=pos, name=f"{short}_{i + 1:02d}_JNT")
            jnts.append(jnt)
        cmds.joint(jnts[0], edit=True, orientJoint="xyz", secondaryAxisOrient="yup", children=True, zeroScaleOrient=True)
        cmds.setAttr(f"{jnts[-1]}.jointOrient", 0, 0, 0)
        cmds.select(jnts[0], replace=True)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="jointsAlongCurve")


def curve_from_joints(degree=3):
    """Generate a NURBS curve snapping through the selected joints in order."""
    sel = cmds.ls(selection=True, long=True) or []
    if len(sel) < 2:
        cmds.warning("Select at least 2 joints (or transforms) in order.")
        return

    pts = [cmds.xform(obj, q=True, ws=True, rp=True) for obj in sel]
    deg = min(degree, len(pts) - 1)

    cmds.undoInfo(openChunk=True, chunkName="curveFromJoints")
    try:
        crv = cmds.curve(degree=deg, point=pts, name="jointChain_CRV")
        cmds.select(crv, replace=True)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="curveFromJoints")


def attach_uv_pin(*args):
    """Pin selected transform(s) onto the first selected mesh or NURBS surface via uvPin."""
    sel = cmds.ls(selection=True, long=True) or []
    if len(sel) < 2:
        cmds.warning("Select the target mesh/surface first, then the object(s) to pin.")
        return

    geo = sel[0]
    targets = sel[1:]
    shapes = cmds.listRelatives(geo, shapes=True, noIntermediate=True, fullPath=True) or []
    if not shapes:
        cmds.warning("First selected object has no valid shape.")
        return

    shp = shapes[0]
    node_type = cmds.nodeType(shp)
    if node_type not in ("mesh", "nurbsSurface"):
        cmds.warning("First selected object must be a polygon mesh or NURBS surface.")
        return

    cmds.undoInfo(openChunk=True, chunkName="attachUVPin")
    try:
        pin = cmds.createNode("uvPin", name=f"{geo.split('|')[-1]}_uvPin")
        if node_type == "mesh":
            cmds.connectAttr(f"{shp}.worldMesh[0]", f"{pin}.deformedGeometry", force=True)
            cpom = cmds.createNode("closestPointOnMesh")
            cmds.connectAttr(f"{shp}.worldMesh[0]", f"{cpom}.inMesh", force=True)
        else:
            cmds.connectAttr(f"{shp}.worldSpace[0]", f"{pin}.deformedGeometry", force=True)
            cpom = cmds.createNode("closestPointOnSurface")
            cmds.connectAttr(f"{shp}.worldSpace[0]", f"{cpom}.inputSurface", force=True)

        for i, tgt in enumerate(targets):
            pos = cmds.xform(tgt, q=True, ws=True, rp=True)
            cmds.setAttr(f"{cpom}.inPosition", pos[0], pos[1], pos[2])
            u = cmds.getAttr(f"{cpom}.parameterU")
            v = cmds.getAttr(f"{cpom}.parameterV")

            cmds.setAttr(f"{pin}.coordinate[{i}].coordinateU", u)
            cmds.setAttr(f"{pin}.coordinate[{i}].coordinateV", v)
            cmds.connectAttr(f"{pin}.outputMatrix[{i}]", f"{tgt}.offsetParentMatrix", force=True)
            cmds.xform(tgt, t=(0, 0, 0), ro=(0, 0, 0))

        cmds.delete(cpom)
        cmds.select(targets, replace=True)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="attachUVPin")


# =========================================================
# TAB 3: NODES & MATRIX
# =========================================================


def matrix_parent_constraint(mo_cb):
    """Wire a multMatrix -> decomposeMatrix parent constraint (Driver -> Driven)."""
    sel = cmds.ls(selection=True, long=True) or []
    if len(sel) != 2:
        cmds.warning("Select Driver first, then Driven object.")
        return

    driver, driven = sel[0], sel[1]
    mo = cmds.checkBox(mo_cb, q=True, value=True)
    short = driven.split("|")[-1]

    cmds.undoInfo(openChunk=True, chunkName="matrixParentConstraint")
    try:
        mm = cmds.createNode("multMatrix", name=f"{short}_MM")
        dm = cmds.createNode("decomposeMatrix", name=f"{short}_DM")

        idx = 0
        if mo:
            drv_m = om.MMatrix(cmds.getAttr(f"{driver}.worldMatrix[0]"))
            drn_m = om.MMatrix(cmds.getAttr(f"{driven}.worldMatrix[0]"))
            offset = drn_m * drv_m.inverse()
            cmds.setAttr(f"{mm}.matrixIn[{idx}]", list(offset), type="matrix")
            idx += 1

        cmds.connectAttr(f"{driver}.worldMatrix[0]", f"{mm}.matrixIn[{idx}]", force=True)
        cmds.connectAttr(f"{driven}.parentInverseMatrix[0]", f"{mm}.matrixIn[{idx + 1}]", force=True)
        cmds.connectAttr(f"{mm}.matrixSum", f"{dm}.inputMatrix", force=True)
        cmds.connectAttr(f"{dm}.outputTranslate", f"{driven}.translate", force=True)
        cmds.connectAttr(f"{dm}.outputRotate", f"{driven}.rotate", force=True)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="matrixParentConstraint")


def quick_blend_colors(attr_field):
    """Select FK, IK, Bind, and Switch_CTRL to wire blendColors for T and R."""
    sel = cmds.ls(selection=True, long=True) or []
    if len(sel) != 4:
        cmds.warning("Select 4 objects in order: FK -> IK -> Bind -> Switch CTRL.")
        return

    fk_obj, ik_obj, bind_obj, sw_ctrl = sel
    attr_name = cmds.textField(attr_field, q=True, text=True).strip() or "FKIK"
    short = bind_obj.split("|")[-1]

    cmds.undoInfo(openChunk=True, chunkName="quickBlendColors")
    try:
        if not cmds.attributeQuery(attr_name, node=sw_ctrl, exists=True):
            cmds.addAttr(sw_ctrl, longName=attr_name, attributeType="float", minValue=0.0, maxValue=1.0, defaultValue=0.0, keyable=True)

        sw_plug = f"{sw_ctrl}.{attr_name}"
        for channel, tag in (("translate", "T"), ("rotate", "R")):
            bc = cmds.createNode("blendColors", name=f"{short}_{tag}_BC")
            cmds.connectAttr(f"{fk_obj}.{channel}", f"{bc}.color1", force=True)
            cmds.connectAttr(f"{ik_obj}.{channel}", f"{bc}.color2", force=True)
            cmds.connectAttr(sw_plug, f"{bc}.blender", force=True)
            cmds.connectAttr(f"{bc}.output", f"{bind_obj}.{channel}", force=True)
        print(f"// Wired blendColors T/R on {short} driven by {sw_ctrl.split('|')[-1]}.{attr_name}")
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="quickBlendColors")


def add_attr_separator(label_field):
    """Add a locked enum divider attribute to selected control(s)."""
    sel = cmds.ls(selection=True, long=True) or []
    if not sel:
        cmds.warning("Select one or more controls first.")
        return

    label = cmds.textField(label_field, q=True, text=True).strip() or "SETTINGS"
    clean_name = "".join(c if c.isalnum() or c == "_" else "_" for c in label)

    cmds.undoInfo(openChunk=True, chunkName="addAttrSeparator")
    try:
        for obj in sel:
            if cmds.attributeQuery(clean_name, node=obj, exists=True):
                continue
            cmds.addAttr(obj, longName=clean_name, niceName=f"--- {label} ---", attributeType="enum", enumName="--------")
            cmds.setAttr(f"{obj}.{clean_name}", channelBox=True)
            cmds.setAttr(f"{obj}.{clean_name}", lock=True)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="addAttrSeparator")


# =========================================================
# TAB 4: RIG AUDIT & GAME EXPORT
# =========================================================


def set_ssc(state):
    """Toggle segmentScaleCompensate on selected joints (or all joints if none selected)."""
    jnts = cmds.ls(selection=True, type="joint", long=True) or cmds.ls(type="joint", long=True) or []
    if not jnts:
        cmds.warning("No joints found.")
        return

    cmds.undoInfo(openChunk=True, chunkName="toggleSSC")
    try:
        for jnt in jnts:
            cmds.setAttr(f"{jnt}.segmentScaleCompensate", state)
        print(f"// Set segmentScaleCompensate = {state} on {len(jnts)} joint(s).")
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="toggleSSC")


def find_dirty_joints(*args):
    """Select all joints in the scene that have non-zero Rotate values."""
    jnts = cmds.ls(type="joint", long=True) or []
    dirty = []
    for jnt in jnts:
        rx, ry, rz = cmds.getAttr(f"{jnt}.rotate")[0]
        if abs(rx) > 1e-4 or abs(ry) > 1e-4 or abs(rz) > 1e-4:
            dirty.append(jnt)

    if dirty:
        cmds.select(dirty, replace=True)
        cmds.warning(f"Found {len(dirty)} joint(s) with non-zero rotation.")
    else:
        cmds.select(clear=True)
        print("// All joints have clean (0, 0, 0) rotations!")


def reset_controls(*args):
    """Reset unlocked T/R to 0 and S to 1 on selected controls."""
    sel = cmds.ls(selection=True, long=True) or []
    if not sel:
        cmds.warning("Select one or more controls first.")
        return

    cmds.undoInfo(openChunk=True, chunkName="resetControls")
    try:
        for obj in sel:
            for attr, default in (("tx", 0), ("ty", 0), ("tz", 0), ("rx", 0), ("ry", 0), ("rz", 0), ("sx", 1), ("sy", 1), ("sz", 1)):
                plug = f"{obj}.{attr}"
                if cmds.objExists(plug) and not cmds.getAttr(plug, lock=True) and not cmds.listConnections(plug, source=True, destination=False):
                    cmds.setAttr(plug, default)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="resetControls")


def nuke_unknown_nodes(*args):
    """Delete unknown nodes and remove dead unknown plugins from the scene."""
    cmds.undoInfo(openChunk=True, chunkName="nukeUnknownNodes")
    try:
        unknowns = cmds.ls(type=("unknown", "unknownDag", "unknownTransform")) or []
        deleted = 0
        for node in unknowns:
            if cmds.objExists(node):
                try:
                    cmds.lockNode(node, lock=False)
                    cmds.delete(node)
                    deleted += 1
                except Exception:
                    pass

        plugins = cmds.unknownPlugin(q=True, list=True) or []
        removed_plugins = 0
        for p in plugins:
            try:
                cmds.unknownPlugin(p, remove=True)
                removed_plugins += 1
            except Exception:
                pass

        print(f"// Cleaned {deleted} unknown node(s) and {removed_plugins} unknown plugin(s).")
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="nukeUnknownNodes")


# =========================================================
# UI
# =========================================================


def show_adv_toolbox():
    if cmds.workspaceControl(WORKSPACE_NAME, exists=True):
        cmds.deleteUI(WORKSPACE_NAME, control=True)

    cmds.workspaceControl(
        WORKSPACE_NAME,
        label="Rigging Toolbox: Advanced",
        retain=False,
        floating=True,
        initialWidth=420,
        initialHeight=420,
    )

    tabs = cmds.tabLayout(innerMarginWidth=6, innerMarginHeight=6)

    # --- Tab 1: Math & Placement ---
    cmds.setParent(tabs)
    tab1 = cmds.columnLayout(adjustableColumn=True, rowSpacing=8, columnAttach=("both", 8))
    add_tab_banner("Exact joint placement, pole vectors, and distance nodes.")

    cmds.text(label="Geometry & Midpoint Placement:", align="left")
    cmds.button(
        label="Joint at Vertex Center (Verts / Edges / Faces)",
        height=36,
        backgroundColor=BG_PRIMARY,
        command=joint_at_vertex_center,
        annotation="Drop a joint at the exact world-space average of selected vertices, edges, or faces.",
    )
    cmds.rowColumnLayout(numberOfColumns=2, columnWidth=[(1, 190), (2, 190)], columnSpacing=[(2, 6)])
    cmds.button(label="Midpoint Locator", height=32, command=lambda *_: midpoint_node(as_joint=False), annotation="Place a locator at the average pivot of 2+ selected objects.")
    cmds.button(label="Midpoint Joint", height=32, command=lambda *_: midpoint_node(as_joint=True), annotation="Place a joint at the average pivot of 2+ selected objects.")
    cmds.setParent(tab1)

    cmds.separator(height=4, style="in")
    cmds.text(label="Auto Pole Vector (Select Start -> Mid -> End):", align="left")
    cmds.rowColumnLayout(numberOfColumns=3, columnWidth=[(1, 100), (2, 70), (3, 210)], columnSpacing=[(2, 4), (3, 6)])
    cmds.text(label="Offset Mult:", align="right")
    pv_mult = cmds.floatField(value=1.0, minValue=0.1, maxValue=10.0, precision=2, annotation="Distance multiplier along the pole vector plane.")
    cmds.button(label="Create Pole Vector Locator", height=32, command=lambda *_: auto_pole_vector(pv_mult), annotation="Spawn a zero-pop pole vector locator on the 3-joint plane.")
    cmds.setParent(tab1)

    cmds.separator(height=4, style="in")
    cmds.text(label="Stretchy Setup Nodes:", align="left")
    cmds.rowColumnLayout(numberOfColumns=2, columnWidth=[(1, 190), (2, 190)], columnSpacing=[(2, 6)])
    cmds.button(label="Distance Node (2 Objs)", height=32, command=create_distance_node, annotation="Wire a world-space distanceBetween node between 2 selected objects.")
    cmds.button(label="Arc-Length Node (Curve)", height=32, command=create_arc_length_node, annotation="Create a curveInfo node for selected NURBS curve(s).")
    cmds.setParent(tab1)

    # --- Tab 2: Curves & Surfaces ---
    cmds.setParent(tabs)
    tab2 = cmds.columnLayout(adjustableColumn=True, rowSpacing=8, columnAttach=("both", 8))
    add_tab_banner("Build chains along curves, curves from chains, and uvPin.")

    cmds.text(label="Joints Along Curve (Select Curve):", align="left")
    cmds.rowColumnLayout(numberOfColumns=3, columnWidth=[(1, 80), (2, 70), (3, 230)], columnSpacing=[(2, 4), (3, 6)])
    cmds.text(label="Count:", align="right")
    jnt_count = cmds.intField(value=5, minValue=2, maxValue=100, annotation="Number of joints to spawn evenly along the curve.")
    cmds.button(label="Build Joint Chain on Curve", height=34, backgroundColor=BG_PRIMARY, command=lambda *_: joints_along_curve(jnt_count), annotation="Spawn N oriented joints evenly along the selected NURBS curve.")
    cmds.setParent(tab2)

    cmds.separator(height=4, style="in")
    cmds.text(label="Curve From Joints (Select Joints in Order):", align="left")
    cmds.rowColumnLayout(numberOfColumns=2, columnWidth=[(1, 190), (2, 190)], columnSpacing=[(2, 6)])
    cmds.button(label="Linear Curve (Deg 1)", height=32, command=lambda *_: curve_from_joints(degree=1), annotation="Create a degree-1 NURBS curve snapping through selected joints.")
    cmds.button(label="Smooth Curve (Deg 3)", height=32, command=lambda *_: curve_from_joints(degree=3), annotation="Create a degree-3 NURBS curve snapping through selected joints.")
    cmds.setParent(tab2)

    cmds.separator(height=4, style="in")
    cmds.text(label="Surface Attachment (Select Geo -> Object(s)):", align="left")
    cmds.button(
        label="Attach via uvPin (Zero Pop)",
        height=36,
        backgroundColor=BG_ACCENT,
        command=attach_uv_pin,
        annotation="Select a mesh or NURBS surface first, then transforms/locators to pin using uvPin.",
    )

    # --- Tab 3: Nodes & Matrix ---
    cmds.setParent(tabs)
    tab3 = cmds.columnLayout(adjustableColumn=True, rowSpacing=8, columnAttach=("both", 8))
    add_tab_banner("Lightweight matrix constraints, blendColors, and separators.")

    cmds.text(label="Matrix Parent Constraint (Driver -> Driven):", align="left")
    mat_mo = cmds.checkBox(label="Maintain Offset", value=True, align="left")
    cmds.button(
        label="Create Matrix Parent Constraint",
        height=34,
        backgroundColor=BG_PRIMARY,
        command=lambda *_: matrix_parent_constraint(mat_mo),
        annotation="Wire multMatrix -> decomposeMatrix for a fast, constraint-free parent link.",
    )

    cmds.separator(height=4, style="in")
    cmds.text(label="FK/IK blendColors (Select FK -> IK -> Bind -> Switch CTRL):", align="left")
    cmds.rowColumnLayout(numberOfColumns=2, columnWidth=[(1, 100), (2, 284)])
    cmds.text(label="Switch Attr: ", align="right")
    sw_attr_field = cmds.textField(text="FKIK", annotation="Name of the 0-1 switch attribute (auto-created if missing).")
    cmds.setParent(tab3)
    cmds.button(
        label="Wire blendColors (T + R)",
        height=34,
        command=lambda *_: quick_blend_colors(sw_attr_field),
        annotation="Connect FK and IK Translate/Rotate into Bind via two blendColors nodes.",
    )

    cmds.separator(height=4, style="in")
    cmds.text(label="Channel Box Divider:", align="left")
    cmds.rowColumnLayout(numberOfColumns=2, columnWidth=[(1, 100), (2, 284)])
    cmds.text(label="Label: ", align="right")
    sep_label = cmds.textField(placeholderText="e.g. SETTINGS", annotation="Header label for the locked enum separator.")
    cmds.setParent(tab3)
    cmds.button(
        label="Add Attribute Separator",
        height=32,
        command=lambda *_: add_attr_separator(sep_label),
        annotation="Add a locked non-keyable enum divider to selected control(s).",
    )

    # --- Tab 4: Audit & Export ---
    cmds.setParent(tabs)
    tab4 = cmds.columnLayout(adjustableColumn=True, rowSpacing=8, columnAttach=("both", 8))
    add_tab_banner("Scene hygiene, joint checks, and game-engine export prep.")

    cmds.text(label="Segment Scale Compensate (Selected or All Joints):", align="left")
    cmds.rowColumnLayout(numberOfColumns=2, columnWidth=[(1, 190), (2, 190)], columnSpacing=[(2, 6)])
    cmds.button(label="SSC OFF (Game Export)", height=34, backgroundColor=BG_PRIMARY, command=lambda *_: set_ssc(False), annotation="Turn segmentScaleCompensate OFF for clean Unreal/Unity export.")
    cmds.button(label="SSC ON (Maya Default)", height=34, command=lambda *_: set_ssc(True), annotation="Turn segmentScaleCompensate ON.")
    cmds.setParent(tab4)

    cmds.separator(height=4, style="in")
    cmds.text(label="Rig Checks & Pose Reset:", align="left")
    cmds.button(
        label="Find Dirty Joints (Non-Zero Rotate)",
        height=34,
        command=find_dirty_joints,
        annotation="Select any joint in the scene that has non-zero Rotate values.",
    )
    cmds.button(
        label="Reset Selected Controls to Default",
        height=34,
        backgroundColor=BG_ACCENT,
        command=reset_controls,
        annotation="Zero unlocked Translate/Rotate and reset Scale to 1 on selected controls.",
    )

    cmds.separator(height=4, style="in")
    cmds.text(label="Scene Cleanup:", align="left")
    cmds.button(
        label="Nuke Unknown Nodes & Dead Plugins",
        height=34,
        backgroundColor=BG_DANGER,
        command=nuke_unknown_nodes,
        annotation="Delete corrupted unknown nodes and remove dead plugin references from the scene.",
    )

    cmds.tabLayout(
        tabs,
        edit=True,
        tabLabel=(
            (tab1, "Math / Place"),
            (tab2, "Curves / Pin"),
            (tab3, "Matrix / Nodes"),
            (tab4, "Audit / Export"),
        ),
    )