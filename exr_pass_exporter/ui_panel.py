"""
UI Panel - User interface panel for the EXR Pass Exporter add-on.

This module creates the UI panel in Render Properties that allows users
to view and select render passes for export and denoising.
"""

import bpy
from bpy.props import BoolProperty, CollectionProperty, StringProperty
from bpy.types import Panel, PropertyGroup
from . import pass_manager
from . import operators


class EXRPassPropertyGroup(PropertyGroup):
    """Property group for storing pass selection state."""
    
    pass_name: StringProperty(
        name="Pass Name",
        description="Internal name of the render pass"
    )
    
    export: BoolProperty(
        name="Export",
        description="Export this pass",
        default=False
    )
    
    denoise: BoolProperty(
        name="Denoise",
        description="Denoise this pass",
        default=False
    )


class EXR_PASS_PT_panel(Panel):
    """Panel for EXR Pass Exporter in Render Properties."""
    
    bl_label = "EXR Pass Exporter"
    bl_idname = "EXR_PASS_PT_panel"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "render"
    bl_options = {'DEFAULT_CLOSED'}
    
    @classmethod
    def poll(cls, context):
        """Only show panel when Cycles is active."""
        return context.scene.render.engine == 'CYCLES'
    
    def draw(self, context):
        """Draw the panel UI."""
        layout = self.layout
        scene = context.scene
        
        # Initialize properties if needed
        if not hasattr(scene, 'exr_pass_passes'):
            scene.exr_pass_passes = CollectionProperty(type=EXRPassPropertyGroup)
        
        # Get available passes
        available_passes = pass_manager.PassManager.get_available_passes()
        
        if not available_passes:
            layout.label(text="No passes available", icon='INFO')
            layout.operator(operators.EXR_PASS_OT_refresh_passes.bl_idname)
            return
        
        # Check denoising requirements
        has_normal, has_albedo = pass_manager.PassManager.check_denoising_requirements()
        
        # Header with refresh button
        row = layout.row()
        row.label(text=f"Found {len(available_passes)} passes", icon='RENDERLAYERS')
        row.operator(operators.EXR_PASS_OT_refresh_passes.bl_idname, icon='FILE_REFRESH', text="")
        
        # Warning if denoising is needed but requirements not met
        if not has_normal or not has_albedo:
            box = layout.box()
            box.alert = True
            box.label(text="Denoising requires:", icon='ERROR')
            if not has_normal:
                box.label(text="  • Denoising Normal pass")
            if not has_albedo:
                box.label(text="  • Denoising Albedo pass")
            box.label(text="Enable these in Render Properties > Passes")
        
        layout.separator()
        
        # Get passes by category
        categorized_passes = pass_manager.PassManager.get_passes_by_category(available_passes)
        
        # Selection controls
        row = layout.row()
        col1 = row.column()
        col2 = row.column()
        col1.label(text="Export")
        col2.label(text="Denoise")
        
        layout.separator()
        
        # Display passes by category
        for category, pass_list in categorized_passes.items():
            # Category header
            box = layout.box()
            row = box.row()
            row.label(text=category, icon='FOLDER')
            
            # Pass checkboxes
            for pass_info in pass_list:
                row = box.row()
                
                # Export checkbox
                col1 = row.column()
                col1.prop(
                    self._get_or_create_pass_prop(scene, pass_info.name),
                    "export",
                    text=pass_info.display_name
                )
                
                # Denoise checkbox (only for passes that can be denoised)
                col2 = row.column()
                if pass_info.can_denoise:
                    col2.prop(
                        self._get_or_create_pass_prop(scene, pass_info.name),
                        "denoise",
                        text=""
                    )
                else:
                    col2.enabled = False
                    col2.label(text="")
        
        layout.separator()
        
        # Action buttons
        row = layout.row()
        row.scale_y = 1.5
        create_op = row.operator(
            operators.EXR_PASS_OT_create_nodes.bl_idname,
            icon='NODE_COMPOSITING',
            text="Create File Output Nodes"
        )
        
        # Update selected passes list before creating nodes
        self._update_selected_passes(scene)
    
    def _get_or_create_pass_prop(self, scene, pass_name):
        """Get or create a property group for a pass."""
        # Find existing property
        for prop in scene.exr_pass_passes:
            if prop.pass_name == pass_name:
                return prop
        
        # Create new property
        new_prop = scene.exr_pass_passes.add()
        new_prop.pass_name = pass_name
        return new_prop
    
    def _update_selected_passes(self, scene):
        """Update the selected passes lists from property groups."""
        selected = []
        denoised = []
        
        for prop in scene.exr_pass_passes:
            if prop.export:
                selected.append(prop.pass_name)
                if prop.denoise:
                    denoised.append(prop.pass_name)
        
        # Store as comma-separated strings (Blender property limitation)
        scene.exr_pass_selected_passes = ','.join(selected) if selected else ''
        scene.exr_pass_denoised_passes = ','.join(denoised) if denoised else ''


def register():
    """Register the UI panel and properties."""
    bpy.utils.register_class(EXRPassPropertyGroup)
    bpy.utils.register_class(EXR_PASS_PT_panel)
    
    # Register scene properties
    if not hasattr(bpy.types.Scene, 'exr_pass_passes'):
        bpy.types.Scene.exr_pass_passes = CollectionProperty(type=EXRPassPropertyGroup)
    if not hasattr(bpy.types.Scene, 'exr_pass_selected_passes'):
        bpy.types.Scene.exr_pass_selected_passes = StringProperty(
            name="Selected Passes",
            description="Comma-separated list of selected pass names",
            default=""
        )
    if not hasattr(bpy.types.Scene, 'exr_pass_denoised_passes'):
        bpy.types.Scene.exr_pass_denoised_passes = StringProperty(
            name="Denoised Passes",
            description="Comma-separated list of denoised pass names",
            default=""
        )


def unregister():
    """Unregister the UI panel and properties."""
    bpy.utils.unregister_class(EXR_PASS_PT_panel)
    bpy.utils.unregister_class(EXRPassPropertyGroup)
    
    # Unregister scene properties
    if hasattr(bpy.types.Scene, 'exr_pass_passes'):
        del bpy.types.Scene.exr_pass_passes
    if hasattr(bpy.types.Scene, 'exr_pass_selected_passes'):
        del bpy.types.Scene.exr_pass_selected_passes
    if hasattr(bpy.types.Scene, 'exr_pass_denoised_passes'):
        del bpy.types.Scene.exr_pass_denoised_passes

