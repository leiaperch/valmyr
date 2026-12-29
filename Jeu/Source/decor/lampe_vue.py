import bpy, sys
from mathutils import Vector
f, img, out = sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; bpy.ops.import_scene.fbx(filepath=f); o = next(o for o in bpy.data.objects if o.type == 'MESH')
m = o.data.materials[0]; m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(img); m.node_tree.links.new(t.outputs[0], b.inputs[0])
for k in (1, 2, 3): c = o.copy(); S.collection.objects.link(c); c.rotation_euler.z += k*1.5708; c.location.x += k*1.1
c = bpy.data.cameras.new('c'); c.lens = 40; q = bpy.data.objects.new('c', c); S.collection.objects.link(q); q.location = (1.65, -4.6, 1.5); q.rotation_euler = (1.53, 0, 0); S.camera = q
l = bpy.data.lights.new('l', 'SUN'); l.energy = 4; lo = bpy.data.objects.new('l', l); lo.rotation_euler = (.9, .2, .3); S.collection.objects.link(lo); w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .5, .5, 1)
S.render.engine = 'BLENDER_EEVEE'; S.eevee.taa_render_samples = 8; S.render.resolution_x, S.render.resolution_y = 1200, 760; S.render.filepath = out; bpy.ops.render.render(write_still=True)
