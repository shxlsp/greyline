# -*- coding: utf-8 -*-
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import qa_lib as q

CODE = r"""
import unreal, json, collections
e_lvl = unreal.EditorLevelLibrary
acts = e_lvl.get_all_level_actors()
cls_count = collections.Counter(a.get_class().get_name() for a in acts)
mesh_info = []
for a in acts:
    comps = a.get_components_by_class(unreal.StaticMeshComponent)
    if comps:
        sm = comps[0].get_editor_property('static_mesh')
        sname = sm.get_name() if sm else 'None'
        loc = a.get_actor_location()
        scl = a.get_actor_scale3d()
        try:
            orig, ext = a.get_actor_bounds(False)
            mesh_info.append({'label': a.get_actor_label(), 'cls': a.get_class().get_name(), 'mesh': sname,
                              'ext': [round(ext.x), round(ext.y), round(ext.z)], 'loc': [round(loc.x), round(loc.y), round(loc.z)]})
        except Exception as ex:
            mesh_info.append({'label': a.get_actor_label(), 'err': str(ex)})
mesh_info.sort(key=lambda m: m.get('ext', [0,0,0])[0] * m.get('ext', [0,0,0])[1] * m.get('ext', [0,0,0])[2], reverse=True)
{'total_actors': len(acts), 'top_classes': cls_count.most_common(25), 'top_blocks': mesh_info[:35], 'sample_mesh_names': list(set(m.get('mesh') for m in mesh_info))[:30]}
"""

if __name__ == "__main__":
    print(q.run_py(CODE))
