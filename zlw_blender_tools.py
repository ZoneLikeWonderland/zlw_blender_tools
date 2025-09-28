bl_info = {
    "name": "Mesh Element Selector",
    "author": "ZLW <zhanglw2@shanghaitech.edu.cn>",
    "version": (1, 0, 1),
    "blender": (3, 0, 0),
    "location": "View3D > Sidebar > Element Selector",
    "description": "Select mesh elements (vertices/edges/faces) from Python arrays or .npy files",
    "category": "Mesh",
    # 替换为你的项目主页与问题跟踪地址（可选，但发布时很有用）
    "doc_url": "https://github.com/yourname/your-repo",
    "tracker_url": "https://github.com/yourname/your-repo/issues",
}

import bpy
import os
import ast
import numpy as np
from bpy.props import StringProperty
from bpy.types import Panel, Operator, PropertyGroup

# ---------- Helpers ----------
def _expand_path(p):
    if not p:
        return p
    p = os.path.expanduser(p)
    p = os.path.abspath(p)
    return p

def _to_numpy_from_text_or_npy(text, expect_pairs=False):
    """
    text: 用户输入的数组文本或 .npy 路径
    expect_pairs: True 表示期望形状为 [K, 2]（用于 Edges）
    """
    if not text:
        raise ValueError("No input provided")

    text = text.strip()
    if text.lower().endswith(".npy"):
        path = _expand_path(text)
        if not os.path.isfile(path):
            raise FileNotFoundError(f"File not found: {path}")
        arr = np.load(path, allow_pickle=False)
    else:
        # 使用安全的 literal_eval 解析 Python 字面量，如 [0,1,2] 或 [[0,1],[1,2]]
        try:
            parsed = ast.literal_eval(text)
        except Exception as e:
            raise ValueError(f"Invalid literal input: {e}")
        arr = np.array(parsed)

    if expect_pairs:
        arr = np.asarray(arr)
        if arr.ndim == 1:
            # 尝试 reshape
            if arr.size % 2 != 0:
                raise ValueError("Edges input must contain an even number of elements to form pairs")
            arr = arr.reshape(-1, 2)
        if arr.shape[-1] != 2:
            raise ValueError("Edges must be shaped as [K, 2]")
        return arr.astype(int)

    # 顶点/面：一维索引
    arr = np.asarray(arr).flatten().astype(int)
    return arr

def _ensure_edit_mode(context):
    if context.mode != 'EDIT_MESH':
        bpy.ops.object.mode_set(mode='EDIT')

def _switch_to_object_mode():
    bpy.ops.object.mode_set(mode='OBJECT')

def _switch_to_edit_mode():
    bpy.ops.object.mode_set(mode='EDIT')

# ---------- Operators ----------
class MESH_OT_select_vertices(Operator):
    """Select vertices from array or .npy file"""
    bl_idname = "mesh.select_vertices_custom"
    bl_label = "Select Vertices"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        obj = context.active_object
        if not obj or obj.type != 'MESH':
            self.report({'WARNING'}, "No active mesh object")
            return {'CANCELLED'}

        input_text = context.scene.mesh_selector_props.vertices_input
        try:
            indices = _to_numpy_from_text_or_npy(input_text, expect_pairs=False)

            _ensure_edit_mode(context)
            bpy.ops.mesh.select_all(action='DESELECT')
            bpy.context.tool_settings.mesh_select_mode = (True, False, False)
            _switch_to_object_mode()

            mesh = obj.data
            valid = 0
            for idx in indices:
                if 0 <= idx < len(mesh.vertices):
                    mesh.vertices[idx].select = True
                    valid += 1
                else:
                    self.report({'WARNING'}, f"Vertex index {idx} out of range")

            _switch_to_edit_mode()
            self.report({'INFO'}, f"Selected {valid} vertices")
            return {'FINISHED'}

        except Exception as e:
            self.report({'ERROR'}, f"Error: {str(e)}")
            return {'CANCELLED'}


class MESH_OT_select_edges(Operator):
    """Select edges from array or .npy file"""
    bl_idname = "mesh.select_edges_custom"
    bl_label = "Select Edges"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        obj = context.active_object
        if not obj or obj.type != 'MESH':
            self.report({'WARNING'}, "No active mesh object")
            return {'CANCELLED'}

        input_text = context.scene.mesh_selector_props.edges_input
        try:
            edge_pairs = _to_numpy_from_text_or_npy(input_text, expect_pairs=True)

            _ensure_edit_mode(context)
            bpy.ops.mesh.select_all(action='DESELECT')
            bpy.context.tool_settings.mesh_select_mode = (False, True, False)
            _switch_to_object_mode()

            mesh = obj.data
            edge_dict = {}
            for i, edge in enumerate(mesh.edges):
                key = tuple(sorted([edge.vertices[0], edge.vertices[1]]))
                edge_dict[key] = i

            selected_count = 0
            for pair in edge_pairs:
                key = tuple(sorted([int(pair[0]), int(pair[1])]))
                if key in edge_dict:
                    mesh.edges[edge_dict[key]].select = True
                    selected_count += 1
                else:
                    self.report({'WARNING'}, f"Edge {pair[0]}-{pair[1]} not found")

            _switch_to_edit_mode()
            self.report({'INFO'}, f"Selected {selected_count} edges")
            return {'FINISHED'}

        except Exception as e:
            self.report({'ERROR'}, f"Error: {str(e)}")
            return {'CANCELLED'}


class MESH_OT_select_faces(Operator):
    """Select faces from array or .npy file"""
    bl_idname = "mesh.select_faces_custom"
    bl_label = "Select Faces"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        obj = context.active_object
        if not obj or obj.type != 'MESH':
            self.report({'WARNING'}, "No active mesh object")
            return {'CANCELLED'}

        input_text = context.scene.mesh_selector_props.faces_input
        try:
            indices = _to_numpy_from_text_or_npy(input_text, expect_pairs=False)

            _ensure_edit_mode(context)
            bpy.ops.mesh.select_all(action='DESELECT')
            bpy.context.tool_settings.mesh_select_mode = (False, False, True)
            _switch_to_object_mode()

            mesh = obj.data
            valid = 0
            for idx in indices:
                if 0 <= idx < len(mesh.polygons):
                    mesh.polygons[idx].select = True
                    valid += 1
                else:
                    self.report({'WARNING'}, f"Face index {idx} out of range")

            _switch_to_edit_mode()
            self.report({'INFO'}, f"Selected {valid} faces")
            return {'FINISHED'}

        except Exception as e:
            self.report({'ERROR'}, f"Error: {str(e)}")
            return {'CANCELLED'}


# ---------- UI ----------
class MeshSelectorProperties(PropertyGroup):
    vertices_input: StringProperty(
        name="Vertices",
        description="Array or .npy file path for vertex indices. e.g. [0,1,2] or ~/v.npy",
        default=""
    )

    edges_input: StringProperty(
        name="Edges",
        description="Array or .npy file path for edge pairs. e.g. [[0,1],[1,2]] or ~/e.npy",
        default=""
    )

    faces_input: StringProperty(
        name="Faces",
        description="Array or .npy file path for face indices. e.g. [0,1,2] or ./f.npy",
        default=""
    )


class VIEW3D_PT_mesh_selector(Panel):
    """Creates a Panel in the 3D viewport sidebar"""
    bl_label = "Element Selector"
    bl_idname = "VIEW3D_PT_mesh_selector"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Element Selector"  # 面板标签页名称

    def draw(self, context):
        layout = self.layout
        props = context.scene.mesh_selector_props

        col = layout.column(align=True)
        col.label(text="Vertices:")
        row = col.row(align=True)
        row.prop(props, "vertices_input", text="")
        col.operator("mesh.select_vertices_custom", text="Select Vertices")

        col.separator()
        col.label(text="Edges:")
        row = col.row(align=True)
        row.prop(props, "edges_input", text="")
        col.operator("mesh.select_edges_custom", text="Select Edges")

        col.separator()
        col.label(text="Faces:")
        row = col.row(align=True)
        row.prop(props, "faces_input", text="")
        col.operator("mesh.select_faces_custom", text="Select Faces")

        col.separator()
        col.separator()
        box = layout.box()
        box.label(text="Usage:", icon='INFO')
        box.label(text="• Vertices: [0,1,2] or ~/path.npy")
        box.label(text="• Edges: [[0,1],[1,2]] or ~/path.npy")
        box.label(text="• Faces: [0,1,2] or ./path.npy")


# ---------- Register ----------
classes = [
    MeshSelectorProperties,
    MESH_OT_select_vertices,
    MESH_OT_select_edges,
    MESH_OT_select_faces,
    VIEW3D_PT_mesh_selector,
]

def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.mesh_selector_props = bpy.props.PointerProperty(type=MeshSelectorProperties)

def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
    del bpy.types.Scene.mesh_selector_props


if __name__ == "__main__":
    register()
