bl_info = {
    "name": "FBX Batch Exporter",
    "author": "Jinze Song",
    "version": (1, 5),
    "blender": (3, 0, 0),
    "location": "View3D > N Panel > FBX Batch Exporter",
    "description": "One-click export of all scene objects as FBX files, with support for adding file name prefixes and suffixes, as well as normal repair.",
    "category": "Import-Export",
}

import bpy
import os
import re

def fix_normals(obj):
    # Execute recalculate normals once to target objects
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    print(f"[FBX Exporter] Fixed Normals: {obj.name}")

def is_valid_name(name):
    # Check invalid characters
    invalid_chars = r'[\\/:*?"<>|]'
    if re.search(invalid_chars, name):
        return False
    return True

def export_selected_objects(export_path, prefix, suffix, do_fix_normals, operator):
    selected_objects = bpy.context.selected_objects
    exported = []
    failed = []

    for obj in selected_objects:
        if obj.type != 'MESH':
            failed.append(f"{obj.name}(Skipped non-mesh object)")
            continue

        original_name = obj.name

        # Check object name's validity
        if not is_valid_name(original_name):
            msg = f"Object '{original_name}' contains invalid characters in name, skipped exporting"
            operator.report({'WARNING'}, msg)  # Warn in INFO
            failed.append(f"{original_name} (invalid name, skip)")
            continue

        temp_name = f"{original_name}_TEMP"
        obj.name = temp_name  # Give target object a temporary name

        # Duplicate an adjustable copy
        copy_obj = obj.copy()
        copy_obj.data = obj.data.copy()
        copy_obj.name = original_name  # Make copy using the original name
        bpy.context.collection.objects.link(copy_obj)

        # Make copy be the only selected object
        bpy.ops.object.select_all(action='DESELECT')
        copy_obj.select_set(True)
        bpy.context.view_layer.objects.active = copy_obj


        # Move copy to world center and apply all changes
        copy_obj.location = (0, 0, 0)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

        # Fix inverted normals if the Fix Normal option enabled
        if do_fix_normals:
            fix_normals(copy_obj)

        safe_name = f"{prefix}{original_name}{suffix}"
        file_path = os.path.join(export_path, f"{safe_name}.fbx")

        try:
            bpy.ops.export_scene.fbx(
                filepath=file_path,
                use_selection=True,
                apply_unit_scale=True,
                bake_space_transform=True
            )
            exported.append(original_name)
        except Exception as e:
            failed.append(f"{original_name}(Export failed:{str(e)})")

        # Delete copy
        bpy.data.objects.remove(copy_obj, do_unlink=True)

        # Give target object's original name back
        obj.name = original_name

    return exported, failed

class BatchFBXExporterPanel(bpy.types.Panel):
    bl_label = "FBX Batch Exporter"
    bl_idname = "VIEW3D_PT_fbx_batch_export"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "FBX Batch Exporter"

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        layout.prop(scene, "fbx_export_path")
        layout.prop(scene, "fbx_prefix")
        layout.prop(scene, "fbx_suffix")
        layout.prop(scene, "fix_normals_before_apply")  # Fix normals before export
        layout.operator("export.batch_fbx", text="Export FBX")

class ExportFBXOperator(bpy.types.Operator):
    bl_idname = "export.batch_fbx"
    bl_label = "FBX Batch Exporter"

    def execute(self, context):
        scene = context.scene
        export_path = scene.fbx_export_path
        prefix = scene.fbx_prefix
        suffix = scene.fbx_suffix
        do_fix_normals = scene.fix_normals_before_apply

        if not os.path.exists(export_path):
            self.report({'ERROR'}, "The export path does not exist")
            return {'CANCELLED'}

        exported, failed = export_selected_objects(
            export_path, prefix, suffix, do_fix_normals, self
        )

        self.report({'INFO'}, f"Export completed! Success: {len(exported)}, Fail: {len(failed)}")
        if failed:
            print("These objects failed:", failed)

        return {'FINISHED'}

def register():
    bpy.utils.register_class(BatchFBXExporterPanel)
    bpy.utils.register_class(ExportFBXOperator)

    bpy.types.Scene.fbx_export_path = bpy.props.StringProperty(
        name="Export Path", subtype='DIR_PATH'
    )
    bpy.types.Scene.fbx_prefix = bpy.props.StringProperty(name="Prefix", default="")
    bpy.types.Scene.fbx_suffix = bpy.props.StringProperty(name="Suffix", default="")
    bpy.types.Scene.fix_normals_before_apply = bpy.props.BoolProperty(
        name="Fix Normals Before Exporting",
        default=False,
        description="Execute recalculate normals before applying all changes."
    )

def unregister():
    bpy.utils.unregister_class(BatchFBXExporterPanel)
    bpy.utils.unregister_class(ExportFBXOperator)

    del bpy.types.Scene.fbx_export_path
    del bpy.types.Scene.fbx_prefix
    del bpy.types.Scene.fbx_suffix
    del bpy.types.Scene.fix_normals_before_apply

if __name__ == "__main__":
    register()
