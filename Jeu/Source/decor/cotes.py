import bpy, sys
from mathutils import Vector
for f in sys.argv[sys.argv.index('--')+1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f); print('##', f.split('/')[-1])
    for o in bpy.data.objects:
        if o.type == 'MESH':
            b = [o.matrix_world@Vector(c) for c in o.bound_box]; print('COTE', o.name, len(o.data.polygons), [round(min(v[i] for v in b), 2) for i in range(3)], [round(max(v[i] for v in b), 2) for i in range(3)], [m.name for m in o.data.materials])
        else: print('COTE', o.type, o.name, [round(x, 3) for x in o.matrix_world.translation])
