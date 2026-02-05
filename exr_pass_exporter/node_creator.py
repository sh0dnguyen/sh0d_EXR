"""
Node Creator - Creates compositor nodes for EXR export and denoising.

This module handles the creation of File Output nodes and Denoise nodes
in the Blender compositor.
"""

import bpy
import os


class NodeCreator:
    """Creates and manages compositor nodes for EXR export."""
    
    @staticmethod
    def ensure_compositor_enabled():
        """
        Ensure the compositor is enabled in the scene.
        
        Returns:
            bool: True if compositor is enabled, False otherwise
        """
        scene = bpy.context.scene
        scene.use_nodes = True
        return scene.use_nodes
    
    @staticmethod
    def get_or_create_render_layers_node():
        """
        Get or create a Render Layers node in the compositor.
        
        Returns:
            bpy.types.Node: Render Layers node
        """
        scene = bpy.context.scene
        node_tree = scene.node_tree
        
        # Look for existing Render Layers node
        for node in node_tree.nodes:
            if node.type == 'R_LAYERS':
                return node
        
        # Create new Render Layers node
        render_node = node_tree.nodes.new(type='CompositorNodeRLayers')
        render_node.location = (-400, 0)
        return render_node
    
    @staticmethod
    def create_file_output_node(pass_name, denoised=False, base_path=None):
        """
        Create a File Output node for a specific pass.
        
        Args:
            pass_name: Name of the render pass
            denoised: Whether this is a denoised pass
            base_path: Base file path (optional)
            
        Returns:
            bpy.types.Node: Created File Output node
        """
        scene = bpy.context.scene
        node_tree = scene.node_tree
        
        # Create File Output node
        file_node = node_tree.nodes.new(type='CompositorNodeOutputFile')
        
        # Set file format to EXR
        file_node.format.file_format = 'OPEN_EXR'
        file_node.format.color_mode = 'RGBA'
        file_node.format.exr_codec = 'ZIP'
        
        # Set file path
        if base_path is None:
            base_path = scene.render.filepath
        
        # Clean base path
        if not base_path:
            base_path = "//render_output"
        
        # Ensure base path ends with separator
        if not base_path.endswith(os.sep) and not base_path.endswith('/'):
            base_path += os.sep
        
        # Create file name
        file_name = pass_name
        if denoised:
            file_name += "_denoised"
        
        file_node.base_path = base_path
        file_node.file_slots.new(name=file_name)
        
        # Set node label
        file_node.label = f"EXR: {pass_name}"
        if denoised:
            file_node.label += " (Denoised)"
        
        return file_node
    
    @staticmethod
    def create_denoise_node():
        """
        Create a Denoise node in the compositor.
        
        Returns:
            bpy.types.Node: Created Denoise node
        """
        scene = bpy.context.scene
        node_tree = scene.node_tree
        
        # Create Denoise node
        denoise_node = node_tree.nodes.new(type='CompositorNodeDenoise')
        denoise_node.label = "Denoise"
        
        return denoise_node
    
    @staticmethod
    def connect_pass_to_file_output(render_node, file_node, pass_name, slot_index=0):
        """
        Connect a render pass to a File Output node.
        
        Args:
            render_node: Render Layers node
            file_node: File Output node
            pass_name: Name of the pass to connect
            slot_index: Index of the file slot in the File Output node
            
        Returns:
            bool: True if connection succeeded, False otherwise
        """
        return NodeCreator.connect_pass_to_node(
            render_node, file_node, pass_name, input_index=slot_index
        )
    
    @staticmethod
    def connect_pass_to_node(render_node, target_node, pass_name, input_index=0):
        """
        Connect a render pass to a node's input socket.
        
        Args:
            render_node: Render Layers node
            target_node: Target node to connect to
            pass_name: Name of the pass to connect
            input_index: Index of the input socket
        """
        node_tree = bpy.context.scene.node_tree
        
        # Map pass names to socket names
        socket_map = {
            'combined': 'Image',
            'diffuse_direct': 'DiffDir',
            'diffuse_indirect': 'DiffInd',
            'diffuse_color': 'DiffCol',
            'glossy_direct': 'GlossDir',
            'glossy_indirect': 'GlossInd',
            'glossy_color': 'GlossCol',
            'transmission_direct': 'TransDir',
            'transmission_indirect': 'TransInd',
            'transmission_color': 'TransCol',
            'volume_direct': 'VolumeDir',
            'volume_indirect': 'VolumeInd',
            'shadow': 'Shadow',
            'ao': 'AO',
            'emission': 'Emit',
            'environment': 'Env',
            'denoising_normal': 'Denoising Normal',
            'denoising_albedo': 'Denoising Albedo',
            'denoising_depth': 'Denoising Depth',
            'depth': 'Depth',
            'normal': 'Normal',
            'uv': 'UV',
            'object_index': 'IndexOB',
            'material_index': 'IndexMA',
            'mist': 'Mist',
            'position': 'Position',
            'vector': 'Vector',
            'render_time': 'Render Time',
            'sample_count': 'Sample Count',
        }
        
        socket_name = socket_map.get(pass_name, pass_name)
        
        # Try to find the socket
        output_socket = None
        for output in render_node.outputs:
            if output.name == socket_name or output.name == pass_name:
                output_socket = output
                break
        
        if output_socket is None:
            # Try AOV passes
            if pass_name.startswith('aov_'):
                aov_name = pass_name.replace('aov_', '')
                for output in render_node.outputs:
                    if output.name == aov_name:
                        output_socket = output
                        break
        
        if output_socket and target_node.inputs:
            if input_index < len(target_node.inputs):
                input_socket = target_node.inputs[input_index]
                if input_socket:
                    node_tree.links.new(output_socket, input_socket)
                    return True
        
        return False
    
    @staticmethod
    def connect_denoise_node(render_node, denoise_node, pass_name, 
                             has_normal=True, has_albedo=True):
        """
        Connect render passes to a Denoise node.
        
        Args:
            render_node: Render Layers node
            denoise_node: Denoise node
            pass_name: Name of the pass to denoise
            has_normal: Whether Denoising Normal pass is available
            has_albedo: Whether Denoising Albedo pass is available
            
        Returns:
            bool: True if main image connection succeeded, False otherwise
        """
        node_tree = bpy.context.scene.node_tree
        
        # Connect the main image pass to Denoise Image input (index 0)
        success = NodeCreator.connect_pass_to_node(
            render_node, denoise_node, pass_name, input_index=0
        )
        
        # Connect Denoising Normal if available (input index 1)
        if has_normal and denoise_node.inputs and len(denoise_node.inputs) > 1:
            NodeCreator.connect_pass_to_node(
                render_node, denoise_node, 'denoising_normal', input_index=1
            )
        
        # Connect Denoising Albedo if available (input index 2)
        if has_albedo and denoise_node.inputs and len(denoise_node.inputs) > 2:
            NodeCreator.connect_pass_to_node(
                render_node, denoise_node, 'denoising_albedo', input_index=2
            )
        
        return success
    
    @staticmethod
    def connect_denoise_to_file_output(denoise_node, file_node):
        """
        Connect a Denoise node output to a File Output node.
        
        Args:
            denoise_node: Denoise node
            file_node: File Output node
        """
        node_tree = bpy.context.scene.node_tree
        
        if denoise_node.outputs and file_node.inputs:
            output_socket = denoise_node.outputs[0]  # Image output
            input_socket = file_node.inputs[0]  # First file slot
            
            if output_socket and input_socket:
                node_tree.links.new(output_socket, input_socket)
    
    @staticmethod
    def organize_nodes(denoise_nodes, file_nodes, start_x=-200, start_y=0, spacing=300):
        """
        Organize nodes in the compositor workspace.
        
        Args:
            denoise_nodes: List of Denoise nodes
            file_nodes: List of File Output nodes
            start_x: Starting X position
            start_y: Starting Y position
            spacing: Spacing between nodes
        """
        current_y = start_y
        
        # Position Denoise nodes on the left
        for i, node in enumerate(denoise_nodes):
            node.location = (start_x - 400, current_y)
            current_y -= spacing
        
        # Reset Y position
        current_y = start_y
        
        # Position File Output nodes on the right
        for i, node in enumerate(file_nodes):
            node.location = (start_x + 200, current_y)
            current_y -= spacing

