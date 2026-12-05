"""First-person body of Yurchik: torso and legs, no arms, no head, no neck.

Run inside Blender (Blender MCP) with blender/yurchik_gmod.blend open:
    ns = {"__name__": "b", "__file__": r"<repo>/blender/build_yurchik_fp_body.py"}
    exec(open(ns["__file__"], encoding="utf-8").read(), ns); ns["build"]()

1. copies YurchikMesh into a separate object YurchikFPBody (the full model stays
   untouched);
2. deletes the faces that mostly follow the arm bones (upper arm, forearm,
   hand, fingers and their helpers) and the neck/head bones - the bones
   themselves stay, the animation does not change;
   Above the armpit everything wider than the jacket side (SHOULDER_X) goes too,
   so no shoulder stub sticks out;
3. closes every new hole (both shoulders, the collar) with a slightly domed
   fan cap textured with the jacket next to it, so there is no gap to look into;
4. strips arm/neck/head weights from what is left, so a swinging arm in the
   walk cycle no longer pulls the shoulder caps;
5. saves the .blend and exports characters/yurchik/yurchik_fp_body.gltf
   (rig + this one mesh, no animations: the game drives it with the skeleton
   of the full yurchik.gltf, which has all the GMod clips).
"""
import collections
import os

import bmesh
import bpy
import mathutils

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else \
    r"C:\Users\mrs\Documents\yuranchik_game\blender"
ROOT = os.path.dirname(HERE)
OUT_GLTF = os.path.join(ROOT, "characters", "yurchik", "yurchik_fp_body.gltf")
NAME = "YurchikFPBody"

ARM_KEYS = ("UpperArm", "Forearm", "Ulna", "Hand", "Finger", "Bicep", "Elbow",
            "Wrist", "Shoulder", "Trapezius", "Anim_Attachment")
HEAD_KEYS = ("Neck1", "Head1")
CAP_DOME = 0.1      # cap centre pushed out by this share of the hole radius
MIN_HOLE_Z = 1.2    # holes below the chest are hems and cuffs of the source model
MAX_CAP_EDGES = 20  # the collar the neck sat in (18 edges) is capped;
                    # bigger rims in the middle (hood 22, open jacket front 70) stay open
SHOULDER_X = 0.21   # above SHOULDER_Z everything wider than this is the shoulder stub left
SHOULDER_Z = 1.33   # after the arm: cut flush with the side of the jacket (else it sticks
                    # out like a horn when walking sideways)
SIDE_HOLE_X = 0.1   # holes this far from the middle are the shoulder cuts: always capped


def _cut_bone(name):
    return any(k in name for k in ARM_KEYS) or any(k in name for k in HEAD_KEYS)


def _boundary_loops(bm):
    seen, loops = set(), []
    for e in bm.edges:
        if not e.is_boundary or e in seen:
            continue
        stack, comp = [e], []
        while stack:
            x = stack.pop()
            if x in seen:
                continue
            seen.add(x)
            comp.append(x)
            for v in x.verts:
                for e2 in v.link_edges:
                    if e2.is_boundary and e2 not in seen:
                        stack.append(e2)
        loops.append(comp)
    return loops


def _ordered_verts(edges):
    """Boundary edges of one hole -> vertices in walking order."""
    adj = collections.defaultdict(list)
    for e in edges:
        a, b = e.verts
        adj[a].append(b)
        adj[b].append(a)
    start = edges[0].verts[0]
    out, prev, cur = [start], None, start
    while True:
        nxt = [v for v in adj[cur] if v is not prev]
        if not nxt or nxt[0] is start:
            break
        prev, cur = cur, nxt[0]
        out.append(cur)
    return out


def _atlas(ob):
    """Pixels of the body atlas (first image texture of the first material)."""
    for node in ob.material_slots[0].material.node_tree.nodes:
        if node.type == "TEX_IMAGE" and node.image:
            img = node.image
            return img.size[0], img.size[1], img.pixels[:]
    return None


def _face_uv(f, uv):
    return sum((l[uv].uv for l in f.loops), mathutils.Vector((0, 0))) / len(f.loops)


def _luma(atlas, st):
    if atlas is None:
        return 0.0
    w, h, px = atlas
    x = min(max(int(st.x % 1.0 * w), 0), w - 1)
    y = min(max(int(st.y % 1.0 * h), 0), h - 1)
    i = (y * w + x) * 4
    return 0.3 * px[i] + 0.59 * px[i + 1] + 0.11 * px[i + 2]


def make_body():
    src = bpy.data.objects["YurchikMesh"]
    old = bpy.data.objects.get(NAME)
    if old:
        bpy.data.objects.remove(old)
    ob = src.copy()
    ob.data = src.data.copy()
    ob.name = NAME
    ob.data.name = NAME
    src.users_collection[0].objects.link(ob)

    groups = {g.index: g.name for g in ob.vertex_groups}
    me = ob.data
    dominant = []
    for v in me.vertices:
        best = max(v.groups, key=lambda g: g.weight, default=None)
        dominant.append(groups[best.group] if best else "")
    bm = bmesh.new()
    bm.from_mesh(me)
    kill = []
    for f in bm.faces:
        votes = collections.Counter(dominant[v.index] for v in f.verts)
        c = f.calc_center_median()
        if _cut_bone(votes.most_common(1)[0][0]) or (abs(c.x) > SHOULDER_X and c.z > SHOULDER_Z):
            kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context="FACES")

    uv = bm.loops.layers.uv.active
    atlas = _atlas(ob)
    deform = bm.verts.layers.deform.verify()
    caps = 0
    for lp in _boundary_loops(bm):
        ring = _ordered_verts(lp)
        cen = sum((v.co for v in ring), mathutils.Vector()) / len(ring)
        if cen.z < MIN_HOLE_Z or (len(lp) > MAX_CAP_EDGES and abs(cen.x) < SIDE_HOLE_X):
            continue  # hems / cuffs, the hood rim and the open jacket front stay open
        # outward = average normal of the faces around the hole
        side = sum((f.normal for e in lp for f in e.link_faces), mathutils.Vector()).normalized()
        radius = sum((v.co - cen).length for v in ring) / len(ring)
        tip = bm.verts.new(cen + side * radius * CAP_DOME)
        # weights of the tip = average of the ring
        acc = collections.defaultdict(float)
        for v in ring:
            for gi, w in v[deform].items():
                acc[gi] += w / len(ring)
        for gi, w in acc.items():
            tip[deform][gi] = w
        # one cloth texel for the whole cap: the darkest neighbour face (jacket / shirt,
        # never the skin of the neck that used to sit in the collar)
        nbs = [f for e in lp for f in e.link_faces]
        nb = min(nbs, key=lambda f: _luma(atlas, _face_uv(f, uv)))
        cap_uv = _face_uv(nb, uv)
        for i, a in enumerate(ring):
            b = ring[(i + 1) % len(ring)]
            try:
                f = bm.faces.new((b, a, tip))
            except ValueError:
                continue
            f.material_index = nb.material_index
            f.smooth = nb.smooth
            for l in f.loops:
                l[uv].uv = cap_uv
        caps += 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bm.to_mesh(me)
    bm.free()

    # weights: drop arm / neck / head, renormalise; orphans go to Spine4
    cut_idx = {i for i, n in groups.items() if _cut_bone(n)}
    spine4 = ob.vertex_groups["ValveBiped.Bip01_Spine4"].index
    for v in me.vertices:
        keep = [(g.group, g.weight) for g in v.groups if g.group not in cut_idx and g.weight > 0]
        for g in list(v.groups):
            if g.group in cut_idx:
                ob.vertex_groups[g.group].remove([v.index])
        total = sum(w for _, w in keep)
        if total <= 1e-6:
            ob.vertex_groups[spine4].add([v.index], 1.0, "REPLACE")
        else:
            for gi, w in keep:
                ob.vertex_groups[gi].add([v.index], w / total, "REPLACE")
    me.validate()
    me.update()
    return ob, len(me.polygons), caps


def export(ob):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    rig = bpy.data.objects["YurchikRig"]
    rig.animation_data.action = None
    for o in (rig, ob):
        o.hide_viewport = False
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.gltf(
        filepath=OUT_GLTF,
        export_format="GLTF_SEPARATE",
        use_selection=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_skins=True,
        export_def_bones=False,     # same 70 bones as yurchik.gltf, so the skin binds match
        export_all_influences=False,
        export_animations=False,
        export_reset_pose_bones=True,
        export_rest_position_armature=True,
        export_yup=True,
        export_apply=False,
    )


def build():
    ob, faces, caps = make_body()
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    print("FP body: %d faces, %d tris, %d caps" % (faces, tris, caps))
    bpy.ops.wm.save_mainfile()
    export(ob)
    return faces, tris, caps
