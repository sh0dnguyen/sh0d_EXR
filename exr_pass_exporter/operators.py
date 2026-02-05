"""
Operators - Blender operators for the EXR Pass Exporter add-on.

This module contains the operators that handle user actions like
refreshing passes and creating compositor nodes.
"""

import bpy
from bpy.props import BoolProperty, StringProperty
from bpy.types import Operator
from . import pass_manager
from . import node_creator


class EXR_PASS_OT_refresh_passes(Operator):
    """Refresh the list of available render passes."""
    
    bl_idname = "exr_pass.refresh_passes"
    bl_label = "Refresh Passes"
    bl_description = "Refresh the list of available render passes"
    bl_options = {'REGISTER', 'UNDO'}
    
    def execute(self, context):
        """Execute the refresh operation."""
        # Force UI update by tagging for redraw
        for area in context.screen.areas:
            if area.type == 'PROPERTIES':
                area.tag_redraw()
        
        self.report({'INFO'}, "Passes refreshed")
        return {'FINISHED'}


class EXR_PASS_OT_create_nodes(Operator):
    """Create File Output nodes and Denoise nodes in the compositor."""
    
    bl_idname = "exr_pass.create_nodes"
    bl_label = "Create File Output Nodes"
    bl_description = "Create File Output nodes for selected passes in the compositor"
    bl_options = {'REGISTER', 'UNDO'}
    
    def execute(self, context):
        """Execute the node creation operation."""
        scene = context.scene
        
        # Check if Cycles is active
        if scene.render.engine != 'CYCLES':
            self.report({'ERROR'}, "Cycles render engine must be active")
            return {'CANCELLED'}
        
        # Get selected passes from scene properties
        if not hasattr(scene, 'exr_pass_selected_passes'):
            self.report({'ERROR'}, "No passes selected")
            return {'CANCELLED'}
        
        # Parse comma-separated strings
        selected_str = scene.exr_pass_selected_passes
        denoised_str = getattr(scene, 'exr_pass_denoised_passes', '')
        
        selected_passes = [p.strip() for p in selected_str.split(',') if p.strip()] if selected_str else []
        denoised_passes = [p.strip() for p in denoised_str.split(',') if p.strip()] if denoised_str else []
        
        if not selected_passes:
            self.report({'ERROR'}, "No passes selected for export")
            return {'CANCELLED'}
        
        # Ensure compositor is enabled
        if not node_creator.NodeCreator.ensure_compositor_enabled():
            self.report({'ERROR'}, "Failed to enable compositor")
            return {'CANCELLED'}
        
        # Get or create Render Layers node
        render_node = node_creator.NodeCreator.get_or_create_render_layers_node()
        
        # Check denoising requirements
        has_normal, has_albedo = pass_manager.PassManager.check_denoising_requirements()
        
        # Warn if denoising is selected but requirements not met
        if denoised_passes:
            missing = []
            if not has_normal:
                missing.append("Denoising Normal")
            if not has_albedo:
                missing.append("Denoising Albedo")
            
            if missing:
                self.report({'WARNING'}, 
                           f"Denoising selected but missing: {', '.join(missing)}. "
                           "Please enable these passes in Render Properties.")
        
        # Create nodes
        denoise_nodes = []
        file_nodes = []
        base_path = scene.render.filepath
        connection_errors = []
        
        for pass_name in selected_passes:
            should_denoise = pass_name in denoised_passes
            
            try:
                if should_denoise and has_normal and has_albedo:
                    # Create Denoise node
                    denoise_node = node_creator.NodeCreator.create_denoise_node()
                    if not denoise_node:
                        connection_errors.append(f"Failed to create Denoise node for {pass_name}")
                        continue
                    
                    denoise_nodes.append(denoise_node)
                    
                    # Connect passes to Denoise node
                    success = node_creator.NodeCreator.connect_denoise_node(
                        render_node, denoise_node, pass_name,
                        has_normal=has_normal, has_albedo=has_albedo
                    )
                    
                    if not success:
                        connection_errors.append(f"Failed to connect {pass_name} to Denoise node")
                    
                    # Create File Output node for denoised pass
                    file_node = node_creator.NodeCreator.create_file_output_node(
                        pass_name, denoised=True, base_path=base_path
                    )
                    if not file_node:
                        connection_errors.append(f"Failed to create File Output node for {pass_name}")
                        continue
                    
                    file_nodes.append(file_node)
                    
                    # Connect Denoise to File Output
                    if not node_creator.NodeCreator.connect_denoise_to_file_output(
                        denoise_node, file_node
                    ):
                        connection_errors.append(f"Failed to connect Denoise to File Output for {pass_name}")
                else:
                    # Create File Output node for regular pass
                    file_node = node_creator.NodeCreator.create_file_output_node(
                        pass_name, denoised=False, base_path=base_path
                    )
                    if not file_node:
                        connection_errors.append(f"Failed to create File Output node for {pass_name}")
                        continue
                    
                    file_nodes.append(file_node)
                    
                    # Connect pass to File Output
                    if not node_creator.NodeCreator.connect_pass_to_file_output(
                        render_node, file_node, pass_name
                    ):
                        connection_errors.append(f"Failed to connect {pass_name} to File Output node")
            except Exception as e:
                connection_errors.append(f"Error processing {pass_name}: {str(e)}")
                continue
        
        # Organize nodes
        node_creator.NodeCreator.organize_nodes(denoise_nodes, file_nodes)
        
        # Report results
        num_nodes = len(file_nodes)
        num_denoised = len(denoise_nodes)
        
        if connection_errors:
            message = f"Created {num_nodes} File Output node(s)"
            if num_denoised > 0:
                message += f" and {num_denoised} Denoise node(s)"
            message += f" with {len(connection_errors)} error(s)"
            self.report({'WARNING'}, message)
            for error in connection_errors[:3]:  # Show first 3 errors
                self.report({'WARNING'}, f"  • {error}")
        else:
            message = f"Created {num_nodes} File Output node(s)"
            if num_denoised > 0:
                message += f" and {num_denoised} Denoise node(s)"
            self.report({'INFO'}, message)
        
        # Switch to Compositor workspace if available
        for window in context.window_manager.windows:
            for area in window.screen.areas:
                if area.type == 'NODE_EDITOR':
                    for space in area.spaces:
                        if space.type == 'NODE_EDITOR':
                            space.tree_type = 'CompositorNodeTree'
                            break
        
        return {'FINISHED'}


def register():
    """Register the operators."""
    bpy.utils.register_class(EXR_PASS_OT_refresh_passes)
    bpy.utils.register_class(EXR_PASS_OT_create_nodes)


def unregister():
    """Unregister the operators."""
    bpy.utils.unregister_class(EXR_PASS_OT_create_nodes)
    bpy.utils.unregister_class(EXR_PASS_OT_refresh_passes)

