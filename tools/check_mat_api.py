# -*- coding: utf-8 -*-
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import qa_lib as q

CODE = r"""
import unreal
ml = unreal.MaterialEditingLibrary
methods = [m for m in dir(ml) if not m.startswith('_')]
m = unreal.EditorAssetLibrary.load_asset('/Game/Materials/M_GlassBlue.M_GlassBlue')
base = {'shading': str(m.get_editor_property('shading_model')), 'blend': str(m.get_editor_property('blend_mode'))}
for prop in ('base_color', 'metallic', 'roughness', 'emissive_color'):
    try:
        node = ml.get_material_property_input_node(m, getattr(unreal.MaterialProperty, {
            'base_color':'MP_BASE_COLOR','metallic':'MP_METALLIC','roughness':'MP_ROUGHNESS','emissive_color':'MP_EMISSIVE_COLOR'
        }[prop]))
        base[prop] = (node.get_class().get_name() if node else 'None',
                      str(node.get_editor_property('parameter_name')) if node and hasattr(node, 'parameter_name') else '')
    except Exception as e:
        base[prop] = 'err:' + str(e)
{'ml_methods': methods, 'glass': base,
 'has_const': hasattr(unreal, 'MaterialExpressionConstant'),
 'has_const3': hasattr(unreal, 'MaterialExpressionConstant3Vector')}
"""

if __name__ == "__main__":
    print(q.run_py(CODE))
