# 確認用: work/<blend> を動き無しの glb に書き出す。使い方: blender -b work/x.blend -P quick_glb.py -- <出力.glb>
import bpy, sys
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_skins=True, export_animations=False, export_yup=True, export_image_format='WEBP', export_attributes=False)
