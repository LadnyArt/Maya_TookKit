import math
import maya.cmds as cmds
import maya.mel as mel

WORKSPACE_NAME = "riggingToolboxWorkspaceControl"
NAME_FIELD = "ctrlNameField"

COLOR_SWATCHES = [
    1, 2, 3, 11, 24,
    21, 12, 10, 25, 4,
    13, 20, 8, 30, 9,
    5, 6, 18, 15, 29,
    28, 7, 27, 19, 23,
    26, 14, 17, 22, 16,
]

ALL_CHANNELS = ["tx", "ty", "tz", "rx", "ry", "rz", "sx", "sy", "sz", "v"]
SDK_STATE = {"driver": None, "driven": []}

# Subtle UI palette (R, G, B)
BG_BANNER = (0.20, 0.20, 0.22)
BG_PRIMARY = (0.24, 0.38, 0.52)
BG_DANGER = (0.48, 0.24, 0.24)
BG_ACCENT = (0.28, 0.34, 0.30)


# --- UI Helper ---


def add_tab_banner(text):
    """Add a compact dark info banner at the top of a tab."""
    cmds.text(
        label=f"  {text}",
        align="left",
        height=24,
        backgroundColor=BG_BANNER,
    )


# --- Control Helpers ---


def get_names(default_name):
    """Read the text field and build control + offset group names."""
    raw_name = cmds.textField(NAME_FIELD, q=True, text=True).strip()
    ctrl_name = raw_name if raw_name else default_name

    if ctrl_name.endswith("_CTRL"):
        offset_name = ctrl_name[:-5] + "_offset"
    else:
        offset_name = f"{ctrl_name}_offset"

    return ctrl_name, offset_name


def wrap_in_offset(ctrl, offset_name):
    """Create an empty offset group at origin and parent the control under it."""
    offset_grp = cmds.group(empty=True, name=offset_name)
    cmds.parent(ctrl, offset_grp)
    cmds.select(ctrl, replace=True)
    return offset_grp


def rename_shapes(ctrl):
    """Cleanly rename all curve shapes under a control transform."""
    shapes = cmds.listRelatives(ctrl, shapes=True, fullPath=True) or []
    short_name = ctrl.split("|")[-1]
    for i, shp in enumerate(shapes):
        suffix = "" if i == 0 else str(i)
        cmds.rename(shp, f"{short_name}Shape{suffix}")


def combine_curves(curves, name):
    """Parent all curve shapes under the first transform and delete extras."""
    main = cmds.rename(curves[0], name)
    for crv in curves[1:]:
        cmds.makeIdentity(crv, apply=True, translate=True, rotate=True, scale=True)
        for shp in cmds.listRelatives(crv, shapes=True, fullPath=True) or []:
            cmds.parent(shp, main, relative=True, shape=True)
        cmds.delete(crv)
    rename_shapes(main)
    return main


def make_linear_ctrl(pts, default_name):
    """Create a degree-1 curve control and wrap it in an offset group."""
    ctrl_name, offset_name = get_names(default_name)
    ctrl = cmds.curve(name=ctrl_name, d=1, p=pts, k=list(range(len(pts))))
    rename_shapes(ctrl)
    wrap_in_offset(ctrl, offset_name)
    return ctrl


# --- Control Shape Builders ---


def create_circle(*args):
    ctrl_name, offset_name = get_names("circle_CTRL")
    ctrl = cmds.circle(
        c=(0, 0, 0),
        nr=(0, 1, 0),
        sw=360,
        r=1,
        d=3,
        ut=0,
        tol=0.000215503,
        s=8,
        ch=False,
        name=ctrl_name,
    )[0]
    wrap_in_offset(ctrl, offset_name)


def create_root_ctrl(*args):
    ctrl_name, offset_name = get_names("root_CTRL")
    radius, shaft_half_w, shaft_length = 2.0, 0.85, 1.8
    head_half_w, head_length, arc_steps, scale = 1.8, 2.0, 10, 1.0

    max_w = radius * 0.65
    if shaft_half_w > max_w:
        shaft_half_w = max_w

    half_angle = math.asin(shaft_half_w / radius)
    fwd_base = math.sqrt(radius**2 - shaft_half_w**2)
    shaft_end = fwd_base + shaft_length
    tip_len = shaft_end + head_length

    def to_world(fwd, side, angle):
        ca, sa = math.cos(angle), math.sin(angle)
        return ((fwd * ca - side * sa) * scale, 0.0, (fwd * sa + side * ca) * scale)

    pts = []
    for i in range(4):
        a = i * (math.pi * 0.5)
        arrow_local = [
            (fwd_base, -shaft_half_w),
            (shaft_end, -shaft_half_w),
            (shaft_end, -head_half_w),
            (tip_len, 0.0),
            (shaft_end, head_half_w),
            (shaft_end, shaft_half_w),
            (fwd_base, shaft_half_w),
        ]
        for fwd, side in arrow_local:
            pts.append(to_world(fwd, side, a))

        arc_start = a + half_angle
        arc_end = (a + math.pi * 0.5) - half_angle
        for s in range(1, arc_steps):
            t = arc_start + (arc_end - arc_start) * (s / float(arc_steps))
            pts.append((radius * math.cos(t) * scale, 0.0, radius * math.sin(t) * scale))

    pts.append(pts[0])
    ctrl = cmds.curve(name=ctrl_name, d=1, p=pts, k=list(range(len(pts))))
    rename_shapes(ctrl)
    wrap_in_offset(ctrl, offset_name)


def create_cube_ctrl(*args):
    pts = [
        (-0.5, -0.5, 0.5), (-0.5, -0.5, -0.5), (0.5, -0.5, -0.5), (0.5, -0.5, 0.5),
        (-0.5, -0.5, 0.5), (-0.5, 0.5, 0.5), (0.5, 0.5, 0.5), (0.5, -0.5, 0.5),
        (0.5, -0.5, -0.5), (0.5, 0.5, -0.5), (0.5, 0.5, 0.5), (-0.5, 0.5, 0.5),
        (-0.5, 0.5, -0.5), (-0.5, -0.5, -0.5), (0.5, -0.5, -0.5), (0.5, 0.5, -0.5),
        (-0.5, 0.5, -0.5),
    ]
    make_linear_ctrl(pts, "cube_CTRL")


def create_pyramid_ctrl(*args):
    pts = [
        (0.0, -0.353553, 0.707107), (-0.707107, -0.353553, 0.0),
        (0.0, -0.353553, -0.707107), (0.707107, -0.353553, 0.0),
        (0.0, -0.353553, 0.707107), (0.0, 0.353553, 0.0),
        (0.707107, -0.353553, 0.0), (0.0, -0.353553, -0.707107),
        (0.0, 0.353553, 0.0), (-0.707107, -0.353553, 0.0),
    ]
    make_linear_ctrl(pts, "pyramid_CTRL")


def create_sphere_ctrl(*args):
    ctrl_name, offset_name = get_names("sphere_CTRL")
    curves = [cmds.circle(nr=(0, 1, 0), r=1, d=3, s=8, ch=False)[0]]
    for angle in (0, 60, 120):
        c = cmds.circle(nr=(1, 0, 0), r=1, d=3, s=8, ch=False)[0]
        cmds.rotate(0, angle, 0, c)
        curves.append(c)
    ctrl = combine_curves(curves, ctrl_name)
    wrap_in_offset(ctrl, offset_name)


def create_arrow_ctrl(*args):
    pts = [
        (2, 0, -1), (2, 0, 0), (2, 0, 1), (0, 0, 1),
        (0, 0, 2), (-2, 0, 0), (0, 0, -2), (0, 0, -1), (2, 0, -1),
    ]
    make_linear_ctrl(pts, "arrow_CTRL")


def create_pin_ctrl(*args):
    ctrl_name, offset_name = get_names("pin_CTRL")
    stem = cmds.curve(d=1, p=[(0, 0, 0), (0, 1.5, 0)], k=[0, 1])
    head = cmds.circle(c=(0, 1.85, 0), nr=(0, 0, 1), r=0.35, d=3, s=8, ch=False)[0]
    ctrl = combine_curves([stem, head], ctrl_name)
    wrap_in_offset(ctrl, offset_name)


def create_diamond_ctrl(*args):
    pts = [
        (0, 0, 1), (1, 0, 0), (0, 0, -1), (-1, 0, 0), (0, 0, 1),
        (0, 1, 0), (0, 0, -1), (0, -1, 0), (0, 0, 1),
        (1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (1, 0, 0),
    ]
    make_linear_ctrl(pts, "diamond_CTRL")


def create_square_ctrl(*args):
    pts = [(-1, 0, 1), (1, 0, 1), (1, 0, -1), (-1, 0, -1), (-1, 0, 1)]
    make_linear_ctrl(pts, "square_CTRL")


def create_gear_ctrl(*args):
    teeth = 8
    r_inner, r_outer = 0.72, 1.0
    pts = []
    step = (2.0 * math.pi) / teeth
    for i in range(teeth):
        a0 = i * step
        a1 = a0 + step * 0.15
        a2 = a0 + step * 0.45
        a3 = a0 + step * 0.60
        pts.append((r_inner * math.cos(a0), 0.0, r_inner * math.sin(a0)))
        pts.append((r_outer * math.cos(a1), 0.0, r_outer * math.sin(a1)))
        pts.append((r_outer * math.cos(a2), 0.0, r_outer * math.sin(a2)))
        pts.append((r_inner * math.cos(a3), 0.0, r_inner * math.sin(a3)))
    pts.append(pts[0])
    make_linear_ctrl(pts, "gear_CTRL")


def create_curved_arrow_ctrl(*args):
    r_in, r_out, r_mid = 0.85, 1.15, 1.0
    r_head_in, r_head_out = 0.65, 1.35
    arc_deg, tip_deg, steps = 50.0, 72.0, 12

    def pt(r, deg):
        rad = math.radians(deg)
        return (r * math.sin(rad), 0.0, r * math.cos(rad))

    pts = [pt(r_mid, tip_deg), pt(r_head_out, arc_deg), pt(r_out, arc_deg)]
    for i in range(1, steps + 1):
        deg = arc_deg - (2.0 * arc_deg) * (i / float(steps))
        pts.append(pt(r_out, deg))
    pts.extend([pt(r_head_out, -arc_deg), pt(r_mid, -tip_deg), pt(r_head_in, -arc_deg), pt(r_in, -arc_deg)])
    for i in range(1, steps + 1):
        deg = -arc_deg + (2.0 * arc_deg) * (i / float(steps))
        pts.append(pt(r_in, deg))
    pts.extend([pt(r_head_in, arc_deg), pt(r_mid, tip_deg)])
    make_linear_ctrl(pts, "curvedArrow_CTRL")


def create_arc_ctrl(*args):
    ctrl_name, offset_name = get_names("arc_CTRL")
    ctrl = cmds.circle(nr=(0, 1, 0), sw=180, r=1, d=3, s=6, ch=False, name=ctrl_name)[0]
    wrap_in_offset(ctrl, offset_name)


def create_goggles_ctrl(*args):
    ctrl_name, offset_name = get_names("goggles_CTRL")
    frame_pts = [
        (-1.2, 0.55, 0), (1.2, 0.55, 0), (1.45, 0.3, 0), (1.45, -0.3, 0),
        (1.2, -0.55, 0), (-1.2, -0.55, 0), (-1.45, -0.3, 0), (-1.45, 0.3, 0),
        (-1.2, 0.55, 0),
    ]
    frame = cmds.curve(d=1, p=frame_pts, k=list(range(len(frame_pts))))
    left_eye = cmds.circle(c=(-0.6, 0, 0), nr=(0, 0, 1), r=0.35, d=3, s=8, ch=False)[0]
    right_eye = cmds.circle(c=(0.6, 0, 0), nr=(0, 0, 1), r=0.35, d=3, s=8, ch=False)[0]
    ctrl = combine_curves([frame, left_eye, right_eye], ctrl_name)
    wrap_in_offset(ctrl, offset_name)


def create_plus_ctrl(*args):
    w, l = 0.35, 1.0
    pts = [
        (-w, 0, l), (w, 0, l), (w, 0, w), (l, 0, w),
        (l, 0, -w), (w, 0, -w), (w, 0, -l), (-w, 0, -l),
        (-w, 0, -w), (-l, 0, -w), (-l, 0, w), (-w, 0, w), (-w, 0, l),
    ]
    make_linear_ctrl(pts, "plus_CTRL")


# --- Color Override Logic ---


def sas_draw_override_proc(toggle, display_type, index_clr, shape_override):
    objects = cmds.ls(selection=True, long=True) or []
    if not objects:
        cmds.warning("Select one or more objects first.")
        return

    display_type = max(0, int(display_type) - 1)
    toggle_val = 1 if toggle else 0
    color_val = int(index_clr)

    cmds.undoInfo(openChunk=True, chunkName="sasDrawOverride")
    try:
        for obj in objects:
            targets = cmds.listRelatives(obj, shapes=True, fullPath=True) or [] if shape_override else [obj]
            for target in targets:
                cmds.setAttr(f"{target}.overrideEnabled", toggle_val)
                cmds.setAttr(f"{target}.overrideRGBColors", 0)
                cmds.setAttr(f"{target}.overrideDisplayType", display_type)
                cmds.setAttr(f"{target}.overrideColor", color_val)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="sasDrawOverride")


# --- Curve Utils Logic ---


def scale_cvs(factor, *args):
    sel = cmds.ls(selection=True, long=True) or []
    if not sel:
        cmds.warning("Select one or more curve controls first.")
        return

    cmds.undoInfo(openChunk=True, chunkName="scaleCVs")
    try:
        for obj in sel:
            shapes = cmds.listRelatives(obj, shapes=True, fullPath=True, type="nurbsCurve") or []
            if not shapes:
                continue
            piv = cmds.xform(obj, q=True, ws=True, rp=True)
            cvs = [f"{shp}.cv[*]" for shp in shapes]
            cmds.scale(factor, factor, factor, cvs, relative=True, pivot=piv)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="scaleCVs")


def rotate_cvs(rx, ry, rz, *args):
    sel = cmds.ls(selection=True, long=True) or []
    if not sel:
        cmds.warning("Select one or more curve controls first.")
        return

    cmds.undoInfo(openChunk=True, chunkName="rotateCVs")
    try:
        for obj in sel:
            shapes = cmds.listRelatives(obj, shapes=True, fullPath=True, type="nurbsCurve") or []
            if not shapes:
                continue
            piv = cmds.xform(obj, q=True, ws=True, rp=True)
            cvs = [f"{shp}.cv[*]" for shp in shapes]
            cmds.rotate(rx, ry, rz, cvs, relative=True, objectSpace=True, pivot=piv)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="rotateCVs")


def mirror_cvs(axis, *args):
    sel = cmds.ls(selection=True, long=True) or []
    if not sel:
        cmds.warning("Select one or more curve controls first.")
        return

    sx = -1 if axis == "x" else 1
    sy = -1 if axis == "y" else 1
    sz = -1 if axis == "z" else 1

    cmds.undoInfo(openChunk=True, chunkName="mirrorCVs")
    try:
        for obj in sel:
            shapes = cmds.listRelatives(obj, shapes=True, fullPath=True, type="nurbsCurve") or []
            if not shapes:
                continue
            piv = cmds.xform(obj, q=True, ws=True, rp=True)
            cvs = [f"{shp}.cv[*]" for shp in shapes]
            cmds.scale(sx, sy, sz, cvs, relative=True, pivot=piv)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="mirrorCVs")


def combine_selected_shapes(*args):
    sel = cmds.ls(selection=True, long=True) or []
    if len(sel) < 2:
        cmds.warning("Select at least two curves (the last selected becomes the parent).")
        return

    cmds.undoInfo(openChunk=True, chunkName="combineShapes")
    try:
        target = sel[-1]
        for obj in sel[:-1]:
            cmds.makeIdentity(obj, apply=True, translate=True, rotate=True, scale=True)
            shapes = cmds.listRelatives(obj, shapes=True, fullPath=True, type="nurbsCurve") or []
            for shp in shapes:
                cmds.parent(shp, target, relative=True, shape=True)
            cmds.delete(obj)
        rename_shapes(target)
        cmds.select(target, replace=True)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="combineShapes")


def replace_curve_shape(*args):
    sel = cmds.ls(selection=True, long=True) or []
    if len(sel) < 2:
        cmds.warning("Select the source curve first, then one or more target controls.")
        return

    source = sel[0]
    targets = sel[1:]

    cmds.undoInfo(openChunk=True, chunkName="replaceCurveShape")
    try:
        for target in targets:
            old_shapes = cmds.listRelatives(target, shapes=True, fullPath=True, type="nurbsCurve") or []
            if old_shapes:
                cmds.delete(old_shapes)

            dup = cmds.duplicate(source, returnRootsOnly=True)[0]
            cmds.makeIdentity(dup, apply=True, translate=True, rotate=True, scale=True)
            new_shapes = cmds.listRelatives(dup, shapes=True, fullPath=True, type="nurbsCurve") or []
            for shp in new_shapes:
                cmds.parent(shp, target, relative=True, shape=True)
            cmds.delete(dup)
            rename_shapes(target)
        cmds.select(targets, replace=True)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="replaceCurveShape")


# --- Lock & Hide Logic ---


def set_channels_state(attrs, lock=True, hide=True):
    sel = cmds.ls(selection=True, long=True) or []
    if not sel:
        cmds.warning("Select one or more objects first.")
        return
    if not attrs:
        cmds.warning("No channels selected.")
        return

    cmds.undoInfo(openChunk=True, chunkName="lockHideAttrs")
    try:
        for obj in sel:
            for attr in attrs:
                plug = f"{obj}.{attr}"
                if not cmds.objExists(plug):
                    continue
                if hide:
                    cmds.setAttr(plug, lock=lock, keyable=False, channelBox=False)
                else:
                    cmds.setAttr(plug, lock=lock, keyable=True)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="lockHideAttrs")


def apply_checked_channels(cb_map, lock, hide):
    attrs = [attr for attr, cb in cb_map.items() if cmds.checkBox(cb, q=True, value=True)]
    set_channels_state(attrs, lock=lock, hide=hide)


# --- Match & Offset Logic ---


def match_transforms(pos=False, rot=False, scl=False, piv=False):
    sel = cmds.ls(selection=True, long=True) or []
    if len(sel) < 2:
        cmds.warning("Select one or more objects to move, then the target last.")
        return

    target = sel[-1]
    sources = sel[:-1]

    cmds.undoInfo(openChunk=True, chunkName="matchTransforms")
    try:
        for src in sources:
            cmds.matchTransform(src, target, position=pos, rotation=rot, scale=scl, pivots=piv)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="matchTransforms")


def snap_offset_to_target(*args):
    sel = cmds.ls(selection=True, long=True) or []
    if len(sel) < 2:
        cmds.warning("Select control(s) first, then the target joint/object last.")
        return

    target = sel[-1]
    ctrls = sel[:-1]

    cmds.undoInfo(openChunk=True, chunkName="snapOffsetToTarget")
    try:
        for ctrl in ctrls:
            parents = cmds.listRelatives(ctrl, parent=True, fullPath=True) or []
            if not parents:
                cmds.warning(f"{ctrl.split('|')[-1]} has no parent offset group.")
                continue
            cmds.matchTransform(parents[0], target, position=True, rotation=True)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="snapOffsetToTarget")


def add_offset_group(*args):
    sel = cmds.ls(selection=True, long=True) or []
    if not sel:
        cmds.warning("Select one or more objects first.")
        return

    cmds.undoInfo(openChunk=True, chunkName="addOffsetGroup")
    try:
        for obj in sel:
            short = obj.split("|")[-1]
            offset_name = (short[:-5] + "_offset") if short.endswith("_CTRL") else f"{short}_offset"
            parents = cmds.listRelatives(obj, parent=True, fullPath=True) or []

            offset_grp = cmds.group(empty=True, name=offset_name)
            cmds.matchTransform(offset_grp, obj, position=True, rotation=True)
            if parents:
                offset_grp = cmds.parent(offset_grp, parents[0])[0]
            cmds.parent(obj, offset_grp)
        cmds.select(sel, replace=True)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="addOffsetGroup")


def freeze_selected(*args):
    sel = cmds.ls(selection=True, long=True) or []
    if not sel:
        cmds.warning("Select one or more objects first.")
        return
    cmds.makeIdentity(sel, apply=True, translate=True, rotate=True, scale=True)


def delete_history_selected(*args):
    sel = cmds.ls(selection=True, long=True) or []
    if not sel:
        cmds.warning("Select one or more objects first.")
        return
    cmds.delete(sel, constructionHistory=True)


# --- SDK Logic ---


def sdk_load_driver(label_ctrl, attr_list):
    sel = cmds.ls(selection=True, long=True) or []
    if not sel:
        cmds.warning("Select a driver object first.")
        return

    driver = sel[0]
    SDK_STATE["driver"] = driver
    cmds.text(label_ctrl, edit=True, label=driver.split("|")[-1])

    attrs = cmds.listAttr(driver, keyable=True) or []
    cmds.textScrollList(attr_list, edit=True, removeAll=True)
    if attrs:
        cmds.textScrollList(attr_list, edit=True, append=attrs)


def sdk_load_driven(label_ctrl, attr_list):
    sel = cmds.ls(selection=True, long=True) or []
    if not sel:
        cmds.warning("Select one or more driven objects first.")
        return

    SDK_STATE["driven"] = sel
    label = sel[0].split("|")[-1] if len(sel) == 1 else f"{len(sel)} objects"
    cmds.text(label_ctrl, edit=True, label=label)

    seen = set()
    attrs = []
    for obj in sel:
        for attr in cmds.listAttr(obj, keyable=True) or []:
            if attr not in seen:
                seen.add(attr)
                attrs.append(attr)

    cmds.textScrollList(attr_list, edit=True, removeAll=True)
    if attrs:
        cmds.textScrollList(attr_list, edit=True, append=attrs)


def sdk_set_key(driver_list, driven_list, linear_cb):
    driver = SDK_STATE.get("driver")
    driven_objs = SDK_STATE.get("driven") or []

    if not driver or not cmds.objExists(driver):
        cmds.warning("Load a valid driver object first.")
        return
    if not driven_objs:
        cmds.warning("Load one or more driven objects first.")
        return

    driver_attrs = cmds.textScrollList(driver_list, q=True, selectItem=True) or []
    driven_attrs = cmds.textScrollList(driven_list, q=True, selectItem=True) or []
    if not driver_attrs:
        cmds.warning("Select a driver attribute.")
        return
    if not driven_attrs:
        cmds.warning("Select one or more driven attributes.")
        return

    driver_plug = f"{driver}.{driver_attrs[0]}"
    tangent = "linear" if cmds.checkBox(linear_cb, q=True, value=True) else "auto"

    cmds.undoInfo(openChunk=True, chunkName="setDrivenKey")
    try:
        keyed = 0
        for obj in driven_objs:
            if not cmds.objExists(obj):
                continue
            for attr in driven_attrs:
                plug = f"{obj}.{attr}"
                if cmds.objExists(plug):
                    cmds.setDrivenKeyframe(
                        plug,
                        currentDriver=driver_plug,
                        inTangentType=tangent,
                        outTangentType=tangent,
                    )
                    keyed += 1
        print(f"// Set {keyed} driven key(s) from {driver.split('|')[-1]}.{driver_attrs[0]}")
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="setDrivenKey")


def sdk_break_connection(driven_list):
    driven_objs = SDK_STATE.get("driven") or []
    if not driven_objs:
        cmds.warning("Load one or more driven objects first.")
        return

    driven_attrs = cmds.textScrollList(driven_list, q=True, selectItem=True) or []
    if not driven_attrs:
        cmds.warning("Select one or more driven attributes to break.")
        return

    cmds.undoInfo(openChunk=True, chunkName="breakSDKConnection")
    try:
        broken = 0
        for obj in driven_objs:
            if not cmds.objExists(obj):
                continue
            for attr in driven_attrs:
                plug = f"{obj}.{attr}"
                if cmds.objExists(plug) and cmds.listConnections(plug, source=True, destination=False):
                    mel.eval(f'CBdeleteConnection "{plug}";')
                    broken += 1
        print(f"// Broke {broken} connection(s).")
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="breakSDKConnection")


# --- Constraints Logic ---


def create_constraint(c_type, mo_cb):
    sel = cmds.ls(selection=True, long=True) or []
    if len(sel) < 2:
        cmds.warning("Select driver(s) first, then the driven object last.")
        return

    mo = cmds.checkBox(mo_cb, q=True, value=True)
    drivers = sel[:-1]
    driven = sel[-1]

    cmds.undoInfo(openChunk=True, chunkName=f"{c_type}Constraint")
    try:
        if c_type == "parent":
            cmds.parentConstraint(drivers, driven, maintainOffset=mo)
        elif c_type == "point":
            cmds.pointConstraint(drivers, driven, maintainOffset=mo)
        elif c_type == "orient":
            cmds.orientConstraint(drivers, driven, maintainOffset=mo)
        elif c_type == "scale":
            cmds.scaleConstraint(drivers, driven, maintainOffset=mo)
        elif c_type == "aim":
            cmds.aimConstraint(drivers, driven, maintainOffset=mo)
        elif c_type == "parentScale":
            cmds.parentConstraint(drivers, driven, maintainOffset=mo)
            cmds.scaleConstraint(drivers, driven, maintainOffset=mo)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName=f"{c_type}Constraint")


def delete_constraints(*args):
    sel = cmds.ls(selection=True, long=True) or []
    if not sel:
        cmds.warning("Select one or more constrained objects first.")
        return

    cmds.undoInfo(openChunk=True, chunkName="deleteConstraints")
    try:
        removed = 0
        for obj in sel:
            constraints = cmds.listRelatives(obj, children=True, type="constraint", fullPath=True) or []
            if constraints:
                cmds.delete(constraints)
                removed += len(constraints)
        print(f"// Deleted {removed} constraint(s).")
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="deleteConstraints")


# --- Joints Logic ---


def toggle_lra(*args):
    sel = cmds.ls(selection=True, long=True) or []
    if not sel:
        cmds.warning("Select one or more joints first.")
        return

    cmds.undoInfo(openChunk=True, chunkName="toggleLRA")
    try:
        for obj in sel:
            if cmds.objExists(f"{obj}.displayLocalAxis"):
                cur = cmds.getAttr(f"{obj}.displayLocalAxis")
                cmds.setAttr(f"{obj}.displayLocalAxis", not cur)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="toggleLRA")


def zero_joint_orient(*args):
    sel = cmds.ls(selection=True, type="joint", long=True) or []
    if not sel:
        cmds.warning("Select one or more joints first.")
        return

    cmds.undoInfo(openChunk=True, chunkName="zeroJointOrient")
    try:
        for jnt in sel:
            cmds.setAttr(f"{jnt}.jointOrient", 0, 0, 0)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="zeroJointOrient")


def joint_at_selection_center(*args):
    sel = cmds.ls(selection=True, flatten=True) or []
    if not sel:
        cmds.warning("Select objects, vertices, edges, or faces first.")
        return

    cmds.undoInfo(openChunk=True, chunkName="jointAtCenter")
    try:
        cluster_node, cluster_handle = cmds.cluster(sel)
        pos = cmds.xform(cluster_handle, q=True, ws=True, rp=True)
        cmds.delete(cluster_handle)
        cmds.select(clear=True)
        jnt = cmds.joint(position=pos)
        cmds.select(jnt, replace=True)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="jointAtCenter")


def scale_joint_radius(factor, *args):
    sel = cmds.ls(selection=True, type="joint", long=True) or []
    if not sel:
        cmds.warning("Select one or more joints first.")
        return

    cmds.undoInfo(openChunk=True, chunkName="scaleJointRadius")
    try:
        for jnt in sel:
            r = cmds.getAttr(f"{jnt}.radius")
            cmds.setAttr(f"{jnt}.radius", max(0.01, r * factor))
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="scaleJointRadius")


def select_joint_hierarchy(*args):
    sel = cmds.ls(selection=True, long=True) or []
    if not sel:
        cmds.warning("Select a root joint first.")
        return
    cmds.select(sel, hierarchy=True)
    jnts = cmds.ls(selection=True, type="joint", long=True) or []
    cmds.select(jnts, replace=True)


# --- Renamer Logic (CometRenamePlus port) ---


def _iter_selected_live():
    """Yield selected nodes by index so hierarchy renames stay valid."""
    i = 0
    while True:
        sel = cmds.ls(selection=True, flatten=True) or []
        if i >= len(sel):
            break
        yield sel[i]
        i += 1


def rename_search_replace(search_field, replace_field):
    search_str = cmds.textField(search_field, q=True, text=True)
    replace_str = cmds.textField(replace_field, q=True, text=True)
    if not search_str:
        cmds.warning("Enter text to search for.")
        return
    if not cmds.ls(selection=True):
        cmds.warning("Select one or more objects first.")
        return

    cmds.undoInfo(openChunk=True, chunkName="searchAndReplace")
    try:
        for item in _iter_selected_live():
            short = item.rpartition("|")[2]
            if search_str in short:
                cmds.rename(item, short.replace(search_str, replace_str))
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="searchAndReplace")


def rename_add_prefix(prefix_field):
    prefix = cmds.textField(prefix_field, q=True, text=True)
    if not prefix:
        cmds.warning("Enter a prefix first.")
        return
    if not cmds.ls(selection=True):
        cmds.warning("Select one or more objects first.")
        return

    cmds.undoInfo(openChunk=True, chunkName="addPrefix")
    try:
        for item in _iter_selected_live():
            cmds.rename(item, prefix + item.rpartition("|")[2])
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="addPrefix")


def rename_add_suffix(suffix_field):
    suffix = cmds.textField(suffix_field, q=True, text=True)
    if not suffix:
        cmds.warning("Enter a suffix first.")
        return
    if not cmds.ls(selection=True):
        cmds.warning("Select one or more objects first.")
        return

    cmds.undoInfo(openChunk=True, chunkName="addSuffix")
    try:
        for item in _iter_selected_live():
            cmds.rename(item, item.rpartition("|")[2] + suffix)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="addSuffix")


def rename_and_number(name_field, start_field, pad_field):
    new_name = cmds.textField(name_field, q=True, text=True)
    if not new_name:
        cmds.warning("Enter a base name first.")
        return
    if not cmds.ls(selection=True):
        cmds.warning("Select one or more objects first.")
        return

    start_num = cmds.intField(start_field, q=True, value=True)
    padding = cmds.intField(pad_field, q=True, value=True)

    cmds.undoInfo(openChunk=True, chunkName="renameAndRenumber")
    try:
        for i, item in enumerate(_iter_selected_live()):
            k = i + start_num
            cmds.rename(item, new_name + str(k).zfill(padding))
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="renameAndRenumber")


# --- Skinning Logic ---


def _get_skin_cluster(mesh):
    """Return the first skinCluster node connected to a mesh, or None."""
    hist = cmds.listHistory(mesh, pruneDagObjects=True) or []
    skins = cmds.ls(hist, type="skinCluster") or []
    return skins[0] if skins else None


def skin_bind(selected_only=True):
    sel = cmds.ls(selection=True, long=True) or []
    joints = cmds.ls(sel, type="joint", long=True) or []
    meshes = [
        obj for obj in sel
        if obj not in joints and cmds.listRelatives(obj, shapes=True, type="mesh")
    ]
    if not joints or not meshes:
        cmds.warning("Select joint(s) and mesh(es) first.")
        return

    cmds.undoInfo(openChunk=True, chunkName="bindSkin")
    try:
        for mesh in meshes:
            cmds.skinCluster(
                joints,
                mesh,
                toSelectedJoints=selected_only,
                bindMethod=0,
                normalizeWeights=1,
                maximumInfluences=4,
            )
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="bindSkin")


def skin_unbind(*args):
    sel = cmds.ls(selection=True, long=True) or []
    if not sel:
        cmds.warning("Select one or more skinned meshes first.")
        return

    cmds.undoInfo(openChunk=True, chunkName="unbindSkin")
    try:
        for obj in sel:
            sc = _get_skin_cluster(obj)
            if sc:
                cmds.skinCluster(sc, edit=True, unbind=True)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="unbindSkin")


def skin_copy_weights(*args):
    sel = cmds.ls(selection=True, long=True) or []
    if len(sel) < 2:
        cmds.warning("Select the source skinned mesh first, then target skinned mesh(es).")
        return

    src_sc = _get_skin_cluster(sel[0])
    if not src_sc:
        cmds.warning("Source mesh has no skinCluster.")
        return

    cmds.undoInfo(openChunk=True, chunkName="copySkinWeights")
    try:
        for dst in sel[1:]:
            dst_sc = _get_skin_cluster(dst)
            if not dst_sc:
                cmds.warning(f"{dst.split('|')[-1]} has no skinCluster—skipping.")
                continue
            cmds.copySkinWeights(
                sourceSkin=src_sc,
                destinationSkin=dst_sc,
                noMirror=True,
                surfaceAssociation="closestPoint",
                influenceAssociation=["oneToOne", "closestJoint"],
            )
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="copySkinWeights")


def skin_mirror_weights(inverse=False):
    sel = cmds.ls(selection=True, long=True) or []
    if not sel:
        cmds.warning("Select one or more skinned meshes first.")
        return

    cmds.undoInfo(openChunk=True, chunkName="mirrorSkinWeights")
    try:
        for obj in sel:
            sc = _get_skin_cluster(obj)
            if not sc:
                continue
            cmds.copySkinWeights(
                sourceSkin=sc,
                destinationSkin=sc,
                mirrorMode="YZ",
                mirrorInverse=inverse,
                surfaceAssociation="closestPoint",
                influenceAssociation=["oneToOne", "closestJoint"],
            )
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="mirrorSkinWeights")


def skin_prune_weights(threshold_field):
    sel = cmds.ls(selection=True, long=True) or []
    if not sel:
        cmds.warning("Select one or more skinned meshes first.")
        return

    thresh = cmds.floatField(threshold_field, q=True, value=True)
    cmds.undoInfo(openChunk=True, chunkName="pruneSkinWeights")
    try:
        for obj in sel:
            sc = _get_skin_cluster(obj)
            if sc:
                cmds.skinPercent(sc, obj, pruneWeights=thresh)
    finally:
        cmds.undoInfo(closeChunk=True, chunkName="pruneSkinWeights")


def skin_remove_unused(*args):
    if not cmds.ls(selection=True):
        cmds.warning("Select a skinned mesh first.")
        return
    mel.eval("removeUnusedInfluences;")


# --- UI ---


def show_ctrl_creator():
    if cmds.workspaceControl(WORKSPACE_NAME, exists=True):
        cmds.deleteUI(WORKSPACE_NAME, control=True)

    SDK_STATE["driver"] = None
    SDK_STATE["driven"] = []

    cmds.workspaceControl(
        WORKSPACE_NAME,
        label="Rigging Toolbox",
        retain=False,
        floating=True,
        initialWidth=545,
        initialHeight=480,
    )

    tabs = cmds.tabLayout(innerMarginWidth=6, innerMarginHeight=6)

    # --- Tab 1: Controls ---
    cmds.setParent(tabs)
    tab1 = cmds.columnLayout(adjustableColumn=True, rowSpacing=8, columnAttach=("both", 8))
    add_tab_banner("Spawn NURBS controls at origin with an auto offset group.")

    cmds.text(label="Control Name (optional):", align="left")
    cmds.textField(
        NAME_FIELD,
        placeholderText="e.g. C_char_root_1_CTRL",
        annotation="Leave blank to use default shape name. Auto-generates matching _offset group.",
    )
    cmds.separator(height=4, style="in")

    cmds.rowColumnLayout(
        numberOfColumns=2,
        columnWidth=[(1, 248), (2, 248)],
        columnSpacing=[(2, 6)],
        rowSpacing=[(i, 6) for i in range(1, 20)],
    )
    buttons = [
        ("Circle", create_circle, "Standard NURBS circle control"),
        ("Root", create_root_ctrl, "Hollow 4-way arrow root control"),
        ("Cube", create_cube_ctrl, "3D wireframe cube control"),
        ("Pyramid", create_pyramid_ctrl, "4-sided pyramid control"),
        ("Sphere", create_sphere_ctrl, "Multi-ring 3D sphere control"),
        ("Arrow", create_arrow_ctrl, "Flat directional arrow control"),
        ("Pin", create_pin_ctrl, "Lollipop pin for fingers, face, or attributes"),
        ("Diamond", create_diamond_ctrl, "3D octahedron for pole vectors or IK"),
        ("Square", create_square_ctrl, "Flat square for IK feet, COG, or chest"),
        ("Gear", create_gear_ctrl, "Cog shape for settings/attribute controls"),
        ("Curved Arrow", create_curved_arrow_ctrl, "Double-ended curved arrow for rotation controls"),
        ("Arc", create_arc_ctrl, "Half-circle saddle for clavicles or hips"),
        ("Goggles", create_goggles_ctrl, "Eye aim control with dual eye circles"),
        ("Plus", create_plus_ctrl, "Flat plus/cross for FK/IK switches or aim"),
    ]
    for label, cmd, tip in buttons:
        cmds.button(label=label, height=34, command=cmd, annotation=tip)

    # --- Tab 2: Color ---
    cmds.setParent(tabs)
    tab2 = cmds.columnLayout(adjustableColumn=True, rowSpacing=6, columnAttach=("both", 10))
    add_tab_banner("Select controls, then click a swatch to set drawing override color.")

    enable_cb = cmds.checkBox(
        height=26,
        label="Enable Override",
        align="left",
        value=True,
        annotation="Turn drawing overrides on or off for selected objects.",
    )
    display_menu = cmds.optionMenu(
        width=160,
        label="Display Type",
        annotation="Set viewport display mode: Normal, Template, or Reference.",
    )
    for label in ("Normal", "Template", "Reference"):
        cmds.menuItem(label=label)

    shape_cb = cmds.checkBox(
        height=26,
        label="Override Shape",
        annotation="Apply color to shape nodes to bypass parent/layer overrides.",
        align="left",
        value=True,
    )

    cmds.gridLayout(
        allowEmptyCells=False,
        numberOfRowsColumns=(6, 5),
        cellWidthHeight=(98, 30),
    )
    for color_index in COLOR_SWATCHES:
        rgb = cmds.colorIndex(color_index, query=True)
        cmds.canvas(
            rgb=rgb,
            annotation=f"Apply Maya color index {color_index} to selection",
            pressCommand=lambda *_args, idx=color_index, en=enable_cb, opt=display_menu, sh=shape_cb: (
                sas_draw_override_proc(
                    cmds.checkBox(en, query=True, value=True),
                    cmds.optionMenu(opt, query=True, select=True),
                    idx,
                    cmds.checkBox(sh, query=True, value=True),
                )
            ),
        )

    # --- Tab 3: Curves ---
    cmds.setParent(tabs)
    tab3 = cmds.columnLayout(adjustableColumn=True, rowSpacing=8, columnAttach=("both", 8))
    add_tab_banner("Edit curve CVs directly without dirtying transform channels.")

    cmds.text(label="Scale CVs:", align="left")
    cmds.rowColumnLayout(
        numberOfColumns=4,
        columnWidth=[(1, 122), (2, 122), (3, 122), (4, 122)],
        columnSpacing=[(2, 4), (3, 4), (4, 4)],
    )
    cmds.button(label="0.5x", height=32, command=lambda *_: scale_cvs(0.5), annotation="Halve curve CV size around pivot")
    cmds.button(label="-10%", height=32, command=lambda *_: scale_cvs(0.9), annotation="Shrink curve CVs by 10%")
    cmds.button(label="+10%", height=32, command=lambda *_: scale_cvs(1.1), annotation="Grow curve CVs by 10%")
    cmds.button(label="2.0x", height=32, command=lambda *_: scale_cvs(2.0), annotation="Double curve CV size around pivot")
    cmds.setParent(tab3)

    cmds.separator(height=4, style="in")
    cmds.text(label="Rotate CVs 90°:", align="left")
    cmds.rowColumnLayout(
        numberOfColumns=3,
        columnWidth=[(1, 165), (2, 165), (3, 165)],
        columnSpacing=[(2, 4), (3, 4)],
    )
    cmds.button(label="X +90°", height=32, command=lambda *_: rotate_cvs(90, 0, 0), annotation="Rotate CVs +90° around local X")
    cmds.button(label="Y +90°", height=32, command=lambda *_: rotate_cvs(0, 90, 0), annotation="Rotate CVs +90° around local Y")
    cmds.button(label="Z +90°", height=32, command=lambda *_: rotate_cvs(0, 0, 90), annotation="Rotate CVs +90° around local Z")
    cmds.setParent(tab3)

    cmds.separator(height=4, style="in")
    cmds.text(label="Mirror CVs:", align="left")
    cmds.rowColumnLayout(
        numberOfColumns=3,
        columnWidth=[(1, 165), (2, 165), (3, 165)],
        columnSpacing=[(2, 4), (3, 4)],
    )
    cmds.button(label="Mirror X", height=32, command=lambda *_: mirror_cvs("x"), annotation="Flip curve CVs across local X")
    cmds.button(label="Mirror Y", height=32, command=lambda *_: mirror_cvs("y"), annotation="Flip curve CVs across local Y")
    cmds.button(label="Mirror Z", height=32, command=lambda *_: mirror_cvs("z"), annotation="Flip curve CVs across local Z")
    cmds.setParent(tab3)

    cmds.separator(height=4, style="in")
    cmds.text(label="Shape Tools:", align="left")
    cmds.button(
        label="Combine Shapes (Last = Parent)",
        height=34,
        command=combine_selected_shapes,
        annotation="Parent all selected curve shapes under the last selected transform.",
    )
    cmds.button(
        label="Replace Shape (Source -> Target)",
        height=34,
        command=replace_curve_shape,
        annotation="Select source curve first, then target control(s) to swap their curve shapes.",
    )

    # --- Tab 4: Lock/Hide ---
    cmds.setParent(tabs)
    tab4 = cmds.columnLayout(adjustableColumn=True, rowSpacing=8, columnAttach=("both", 8))
    add_tab_banner("Lock and hide unused channels on selected controls.")

    cmds.text(label="Quick Lock & Hide:", align="left")
    cmds.rowColumnLayout(
        numberOfColumns=2,
        columnWidth=[(1, 248), (2, 248)],
        columnSpacing=[(2, 6)],
        rowSpacing=[(1, 6), (2, 6)],
    )
    cmds.button(label="Translate", height=32, command=lambda *_: set_channels_state(["tx", "ty", "tz"], True, True), annotation="Lock & hide Translate X/Y/Z")
    cmds.button(label="Rotate", height=32, command=lambda *_: set_channels_state(["rx", "ry", "rz"], True, True), annotation="Lock & hide Rotate X/Y/Z")
    cmds.button(label="Scale", height=32, command=lambda *_: set_channels_state(["sx", "sy", "sz"], True, True), annotation="Lock & hide Scale X/Y/Z")
    cmds.button(label="Visibility", height=32, command=lambda *_: set_channels_state(["v"], True, True), annotation="Lock & hide Visibility")
    cmds.setParent(tab4)

    cmds.button(
        label="Scale + Visibility",
        height=32,
        backgroundColor=BG_PRIMARY,
        command=lambda *_: set_channels_state(["sx", "sy", "sz", "v"], True, True),
        annotation="Lock & hide Scale X/Y/Z and Visibility (standard control cleanup).",
    )

    cmds.separator(height=4, style="in")
    cmds.text(label="Individual Channels:", align="left")

    cb_map = {}
    cmds.rowColumnLayout(
        numberOfColumns=4,
        columnWidth=[(1, 128), (2, 124), (3, 124), (4, 124)],
        rowSpacing=[(1, 4), (2, 4), (3, 4)],
    )
    for row_label, prefix in (("Translate", "t"), ("Rotate", "r"), ("Scale", "s")):
        cmds.text(label=row_label, align="left")
        for axis in ("x", "y", "z"):
            attr = f"{prefix}{axis}"
            cb_map[attr] = cmds.checkBox(label=axis.upper(), value=False)
    cmds.setParent(tab4)

    cb_map["v"] = cmds.checkBox(label="Visibility", value=False, align="left")

    cmds.rowColumnLayout(
        numberOfColumns=2,
        columnWidth=[(1, 248), (2, 248)],
        columnSpacing=[(2, 6)],
    )
    cmds.button(
        label="Lock & Hide Checked",
        height=32,
        command=lambda *_: apply_checked_channels(cb_map, True, True),
        annotation="Lock and hide only the checked channels above.",
    )
    cmds.button(
        label="Unlock & Show Checked",
        height=32,
        command=lambda *_: apply_checked_channels(cb_map, False, False),
        annotation="Unlock and restore only the checked channels above.",
    )
    cmds.setParent(tab4)

    cmds.separator(height=4, style="in")
    cmds.button(
        label="Unlock & Show All",
        height=34,
        backgroundColor=BG_ACCENT,
        command=lambda *_: set_channels_state(ALL_CHANNELS, False, False),
        annotation="Unlock and show all Translate, Rotate, Scale, and Visibility channels.",
    )

    # --- Tab 5: Match ---
    cmds.setParent(tabs)
    tab5 = cmds.columnLayout(adjustableColumn=True, rowSpacing=8, columnAttach=("both", 8))
    add_tab_banner("Match transforms (Obj -> Target) and manage offset groups.")

    cmds.text(label="Match Transforms:", align="left")
    cmds.button(
        label="Match All (Translate + Rotate)",
        height=34,
        backgroundColor=BG_PRIMARY,
        command=lambda *_: match_transforms(pos=True, rot=True),
        annotation="Select object(s) to move first, then target last.",
    )
    cmds.rowColumnLayout(
        numberOfColumns=3,
        columnWidth=[(1, 165), (2, 165), (3, 165)],
        columnSpacing=[(2, 4), (3, 4)],
    )
    cmds.button(label="Translate", height=32, command=lambda *_: match_transforms(pos=True), annotation="Match world position only (Obj -> Target)")
    cmds.button(label="Rotate", height=32, command=lambda *_: match_transforms(rot=True), annotation="Match world rotation only (Obj -> Target)")
    cmds.button(label="Pivots", height=32, command=lambda *_: match_transforms(piv=True), annotation="Match pivot position (Obj -> Target)")
    cmds.setParent(tab5)

    cmds.separator(height=6, style="in")
    cmds.text(label="Offset Groups:", align="left")
    cmds.button(
        label="Add Offset Group (Zero Out)",
        height=34,
        command=add_offset_group,
        annotation="Wrap selected object(s) in a matched offset group to zero out channels.",
    )
    cmds.button(
        label="Snap Parent Offset -> Target",
        height=34,
        command=snap_offset_to_target,
        annotation="Select control(s) first, then target joint last. Moves the control's parent offset group.",
    )

    cmds.separator(height=6, style="in")
    cmds.text(label="Cleanup:", align="left")
    cmds.rowColumnLayout(
        numberOfColumns=2,
        columnWidth=[(1, 248), (2, 248)],
        columnSpacing=[(2, 6)],
    )
    cmds.button(label="Freeze Transforms", height=32, command=freeze_selected, annotation="Freeze translate, rotate, and scale on selection")
    cmds.button(label="Delete History", height=32, command=delete_history_selected, annotation="Delete construction history on selection")

    # --- Tab 6: SDK ---
    cmds.setParent(tabs)
    tab6 = cmds.columnLayout(adjustableColumn=True, rowSpacing=8, columnAttach=("both", 8))
    add_tab_banner("Load Driver & Driven, select attributes, then key at 2+ poses.")

    cmds.rowColumnLayout(
        numberOfColumns=2,
        columnWidth=[(1, 248), (2, 248)],
        columnSpacing=[(2, 6)],
        rowSpacing=[(1, 4), (2, 4), (3, 4)],
    )

    driver_btn = cmds.button(label="Load Driver", height=30, annotation="Load the selected object as the SDK driver.")
    driven_btn = cmds.button(label="Load Driven", height=30, annotation="Load one or more selected objects as SDK driven targets.")

    driver_lbl = cmds.text(label="(none)", align="center")
    driven_lbl = cmds.text(label="(none)", align="center")

    driver_list = cmds.textScrollList(height=195, allowMultiSelection=False)
    driven_list = cmds.textScrollList(height=195, allowMultiSelection=True)
    cmds.setParent(tab6)

    cmds.button(driver_btn, edit=True, command=lambda *_: sdk_load_driver(driver_lbl, driver_list))
    cmds.button(driven_btn, edit=True, command=lambda *_: sdk_load_driven(driven_lbl, driven_list))

    linear_cb = cmds.checkBox(
        label="Linear Tangents",
        value=True,
        align="left",
        annotation="Use linear tangents (recommended for foot roll and mechanical rigs).",
    )
    cmds.button(
        label="Set Driven Key",
        height=34,
        backgroundColor=BG_PRIMARY,
        command=lambda *_: sdk_set_key(driver_list, driven_list, linear_cb),
        annotation="Key highlighted driven attribute(s) against the highlighted driver attribute.",
    )
    cmds.button(
        label="Break Connection (Driven)",
        height=32,
        backgroundColor=BG_DANGER,
        command=lambda *_: sdk_break_connection(driven_list),
        annotation="Disconnect highlighted driven attribute(s) and remove orphaned animCurves.",
    )

    # --- Tab 7: Constraints ---
    cmds.setParent(tabs)
    tab7 = cmds.columnLayout(adjustableColumn=True, rowSpacing=8, columnAttach=("both", 8))
    add_tab_banner("Select Driver(s) first, then Driven object last.")

    mo_cb = cmds.checkBox(
        label="Maintain Offset",
        value=True,
        align="left",
        annotation="Preserve the current offset between driver and driven when constraining.",
    )

    cmds.rowColumnLayout(
        numberOfColumns=2,
        columnWidth=[(1, 248), (2, 248)],
        columnSpacing=[(2, 6)],
        rowSpacing=[(1, 6), (2, 6), (3, 6)],
    )
    cmds.button(label="Parent", height=36, command=lambda *_: create_constraint("parent", mo_cb), annotation="Parent Constraint (Translate + Rotate)")
    cmds.button(label="Point", height=36, command=lambda *_: create_constraint("point", mo_cb), annotation="Point Constraint (Translate only)")
    cmds.button(label="Orient", height=36, command=lambda *_: create_constraint("orient", mo_cb), annotation="Orient Constraint (Rotate only)")
    cmds.button(label="Scale", height=36, command=lambda *_: create_constraint("scale", mo_cb), annotation="Scale Constraint (Scale only)")
    cmds.button(label="Aim", height=36, command=lambda *_: create_constraint("aim", mo_cb), annotation="Aim Constraint (Point towards driver)")
    cmds.button(
        label="Parent + Scale",
        height=36,
        backgroundColor=BG_PRIMARY,
        command=lambda *_: create_constraint("parentScale", mo_cb),
        annotation="Apply both a Parent Constraint and a Scale Constraint at once.",
    )
    cmds.setParent(tab7)

    cmds.separator(height=8, style="in")
    cmds.button(
        label="Delete Constraints on Selected",
        height=34,
        backgroundColor=BG_DANGER,
        command=delete_constraints,
        annotation="Delete all constraint nodes parented under the selected object(s).",
    )

    # --- Tab 8: Joints ---
    cmds.setParent(tabs)
    tab8 = cmds.columnLayout(adjustableColumn=True, rowSpacing=8, columnAttach=("both", 8))
    add_tab_banner("Quick joint creation, orientation, and viewport display tools.")

    cmds.text(label="Creation & Selection:", align="left")
    cmds.button(
        label="Joint at Selection Center",
        height=34,
        backgroundColor=BG_PRIMARY,
        command=joint_at_selection_center,
        annotation="Create a new joint at the world center of selected objects, edges, verts, or faces.",
    )
    cmds.button(
        label="Select Joint Hierarchy",
        height=32,
        command=select_joint_hierarchy,
        annotation="Select all joints in the hierarchy below the selected joint(s).",
    )

    cmds.separator(height=6, style="in")
    cmds.text(label="Orientation & Display:", align="left")
    cmds.rowColumnLayout(
        numberOfColumns=2,
        columnWidth=[(1, 248), (2, 248)],
        columnSpacing=[(2, 6)],
        rowSpacing=[(1, 6), (2, 6)],
    )
    cmds.button(label="Toggle LRA", height=34, command=toggle_lra, annotation="Toggle Local Rotation Axes visibility on selected joints.")
    cmds.button(label="Zero Joint Orient", height=34, command=zero_joint_orient, annotation="Set Joint Orient X/Y/Z to 0 on selected joints (great for end joints).")
    cmds.button(label="Radius -25%", height=32, command=lambda *_: scale_joint_radius(0.75), annotation="Shrink display radius of selected joints by 25%.")
    cmds.button(label="Radius +25%", height=32, command=lambda *_: scale_joint_radius(1.25), annotation="Increase display radius of selected joints by 25%.")
    cmds.setParent(tab8)

    cmds.separator(height=6, style="in")
    cmds.button(
        label="Open Orient Joint Options",
        height=32,
        command=lambda *_: mel.eval("OrientJointOptions;"),
        annotation="Open Maya's native Orient Joint option box.",
    )

    # --- Tab 9: Rename ---
    cmds.setParent(tabs)
    tab9 = cmds.columnLayout(adjustableColumn=True, rowSpacing=6, columnAttach=("both", 8))
    add_tab_banner("Batch rename selected nodes (CometRenamePlus port).")

    cmds.rowColumnLayout(
        numberOfColumns=2,
        columnWidth=[(1, 70), (2, 432)],
        rowSpacing=[(1, 4), (2, 4)],
    )
    cmds.text(label="Search: ", align="right")
    ren_search = cmds.textField(placeholderText="e.g. L_", annotation="Text to find in selected node names.")
    cmds.text(label="Replace: ", align="right")
    ren_replace = cmds.textField(placeholderText="e.g. R_", annotation="Replacement text (leave blank to strip).")
    cmds.setParent(tab9)
    cmds.button(
        label="Search and Replace",
        height=30,
        command=lambda *_: rename_search_replace(ren_search, ren_replace),
        annotation="Replace matching text in all selected node names.",
    )

    cmds.separator(height=4, style="in")

    cmds.rowColumnLayout(numberOfColumns=2, columnWidth=[(1, 70), (2, 432)])
    cmds.text(label="Prefix: ", align="right")
    ren_prefix = cmds.textField(placeholderText="e.g. L_", annotation="Text to prepend to selected node names.")
    cmds.setParent(tab9)
    cmds.button(
        label="Add Prefix",
        height=30,
        command=lambda *_: rename_add_prefix(ren_prefix),
        annotation="Add prefix to the start of all selected node names.",
    )

    cmds.separator(height=4, style="in")

    cmds.rowColumnLayout(numberOfColumns=2, columnWidth=[(1, 70), (2, 432)])
    cmds.text(label="Suffix: ", align="right")
    ren_suffix = cmds.textField(placeholderText="e.g. _JNT", annotation="Text to append to selected node names.")
    cmds.setParent(tab9)
    cmds.button(
        label="Add Suffix",
        height=30,
        command=lambda *_: rename_add_suffix(ren_suffix),
        annotation="Add suffix to the end of all selected node names.",
    )

    cmds.separator(height=4, style="in")

    cmds.rowColumnLayout(
        numberOfColumns=2,
        columnWidth=[(1, 70), (2, 432)],
        rowSpacing=[(1, 4)],
    )
    cmds.text(label="Rename: ", align="right")
    ren_base = cmds.textField(placeholderText="e.g. C_spine_", annotation="Base name before the number.")
    cmds.setParent(tab9)

    cmds.rowColumnLayout(
        numberOfColumns=4,
        columnWidth=[(1, 70), (2, 85), (3, 75), (4, 85)],
    )
    cmds.text(label="Start #: ", align="right")
    ren_start = cmds.intField(value=1, minValue=0, annotation="Starting number for the first selected object.")
    cmds.text(label="Padding: ", align="right")
    ren_pad = cmds.intField(value=2, minValue=0, maxValue=10, annotation="Minimum digit count (e.g. 2 -> 01, 02).")
    cmds.setParent(tab9)

    cmds.button(
        label="Rename and Number",
        height=32,
        backgroundColor=BG_PRIMARY,
        command=lambda *_: rename_and_number(ren_base, ren_start, ren_pad),
        annotation="Rename selected objects sequentially using Base Name + padded number.",
    )

    # --- Tab 10: Skin ---
    cmds.setParent(tabs)
    tab10 = cmds.columnLayout(adjustableColumn=True, rowSpacing=8, columnAttach=("both", 8))
    add_tab_banner("Quick bind, copy/mirror weights, prune, and paint tools.")

    cmds.text(label="Binding (Select Joints + Mesh):", align="left")
    cmds.rowColumnLayout(
        numberOfColumns=2,
        columnWidth=[(1, 248), (2, 248)],
        columnSpacing=[(2, 6)],
    )
    cmds.button(
        label="Bind (Selected Joints)",
        height=34,
        backgroundColor=BG_PRIMARY,
        command=lambda *_: skin_bind(selected_only=True),
        annotation="Bind only the selected joints to the selected mesh(es) (max 4 influences).",
    )
    cmds.button(
        label="Bind (Joint Hierarchy)",
        height=34,
        command=lambda *_: skin_bind(selected_only=False),
        annotation="Bind the full joint hierarchy below the selected joint(s) to the mesh(es).",
    )
    cmds.setParent(tab10)

    cmds.separator(height=4, style="in")
    cmds.text(label="Weights:", align="left")
    cmds.button(
        label="Copy Skin Weights (Source -> Target)",
        height=34,
        command=skin_copy_weights,
        annotation="Select source skinned mesh first, then target skinned mesh(es).",
    )
    cmds.rowColumnLayout(
        numberOfColumns=2,
        columnWidth=[(1, 248), (2, 248)],
        columnSpacing=[(2, 6)],
    )
    cmds.button(
        label="Mirror Weights (+X -> -X)",
        height=32,
        command=lambda *_: skin_mirror_weights(inverse=False),
        annotation="Mirror skin weights across YZ plane from +X to -X.",
    )
    cmds.button(
        label="Mirror Weights (-X -> +X)",
        height=32,
        command=lambda *_: skin_mirror_weights(inverse=True),
        annotation="Mirror skin weights across YZ plane from -X to +X.",
    )
    cmds.setParent(tab10)

    cmds.separator(height=4, style="in")
    cmds.text(label="Cleanup & Paint:", align="left")
    cmds.rowColumnLayout(
        numberOfColumns=3,
        columnWidth=[(1, 105), (2, 85), (3, 304)],
        columnSpacing=[(2, 4), (3, 6)],
    )
    cmds.text(label="Prune Below:", align="right")
    prune_field = cmds.floatField(value=0.01, minValue=0.0001, maxValue=1.0, precision=4, annotation="Weights below this threshold will be pruned to 0.")
    cmds.button(
        label="Prune Small Weights",
        height=30,
        command=lambda *_: skin_prune_weights(prune_field),
        annotation="Remove tiny stray weights below the threshold on selected mesh(es).",
    )
    cmds.setParent(tab10)

    cmds.rowColumnLayout(
        numberOfColumns=2,
        columnWidth=[(1, 248), (2, 248)],
        columnSpacing=[(2, 6)],
    )
    cmds.button(
        label="Remove Unused Influences",
        height=32,
        command=skin_remove_unused,
        annotation="Remove joints with zero weight from the selected skinCluster.",
    )
    cmds.button(
        label="Paint Skin Weights Tool",
        height=32,
        backgroundColor=BG_ACCENT,
        command=lambda *_: mel.eval("ArtPaintSkinWeightsTool;"),
        annotation="Switch to Maya's Paint Skin Weights brush.",
    )
    cmds.setParent(tab10)

    cmds.separator(height=4, style="in")
    cmds.button(
        label="Unbind Skin",
        height=32,
        backgroundColor=BG_DANGER,
        command=skin_unbind,
        annotation="Detach skinCluster from selected mesh(es).",
    )

    cmds.tabLayout(
        tabs,
        edit=True,
        tabLabel=(
            (tab1, "Controls"),
            (tab2, "Color"),
            (tab3, "Curves"),
            (tab4, "Lock/Hide"),
            (tab5, "Match"),
            (tab6, "SDK"),
            (tab7, "Constraints"),
            (tab8, "Joints"),
            (tab9, "Rename"),
            (tab10, "Skin"),
        ),
    )