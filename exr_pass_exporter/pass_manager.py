"""
Pass Manager - Discovers and manages available Cycles render passes.

This module scans the current Blender scene for available render passes
and categorizes them for display in the UI.
"""

import bpy


class PassInfo:
    """Information about a render pass."""
    
    def __init__(self, name, display_name, category, can_denoise=False):
        self.name = name
        self.display_name = display_name
        self.category = category
        self.can_denoise = can_denoise
        self.enabled = False


class PassManager:
    """Manages discovery and categorization of render passes."""
    
    # Standard Cycles passes mapping
    STANDARD_PASSES = {
        # Beauty/Combined
        'combined': PassInfo('combined', 'Combined', 'Beauty', can_denoise=True),
        
        # Lighting
        'diffuse_direct': PassInfo('diffuse_direct', 'Diffuse Direct', 'Lighting'),
        'diffuse_indirect': PassInfo('diffuse_indirect', 'Diffuse Indirect', 'Lighting'),
        'diffuse_color': PassInfo('diffuse_color', 'Diffuse Color', 'Lighting'),
        'glossy_direct': PassInfo('glossy_direct', 'Glossy Direct', 'Lighting'),
        'glossy_indirect': PassInfo('glossy_indirect', 'Glossy Indirect', 'Lighting'),
        'glossy_color': PassInfo('glossy_color', 'Glossy Color', 'Lighting'),
        'transmission_direct': PassInfo('transmission_direct', 'Transmission Direct', 'Lighting'),
        'transmission_indirect': PassInfo('transmission_indirect', 'Transmission Indirect', 'Lighting'),
        'transmission_color': PassInfo('transmission_color', 'Transmission Color', 'Lighting'),
        'volume_direct': PassInfo('volume_direct', 'Volume Direct', 'Lighting'),
        'volume_indirect': PassInfo('volume_indirect', 'Volume Indirect', 'Lighting'),
        
        # Shadows
        'shadow': PassInfo('shadow', 'Shadow', 'Shadows'),
        
        # Ambient Occlusion
        'ao': PassInfo('ao', 'Ambient Occlusion', 'Shadows'),
        
        # Emission
        'emission': PassInfo('emission', 'Emission', 'Lighting'),
        
        # Environment
        'environment': PassInfo('environment', 'Environment', 'Lighting'),
        
        # Denoising (required for denoising)
        'denoising_normal': PassInfo('denoising_normal', 'Denoising Normal', 'Denoising'),
        'denoising_albedo': PassInfo('denoising_albedo', 'Denoising Albedo', 'Denoising'),
        'denoising_depth': PassInfo('denoising_depth', 'Denoising Depth', 'Denoising'),
        
        # Data passes
        'depth': PassInfo('depth', 'Depth', 'Data'),
        'normal': PassInfo('normal', 'Normal', 'Data'),
        'uv': PassInfo('uv', 'UV', 'Data'),
        'object_index': PassInfo('object_index', 'Object Index', 'Data'),
        'material_index': PassInfo('material_index', 'Material Index', 'Data'),
        'mist': PassInfo('mist', 'Mist', 'Data'),
        'position': PassInfo('position', 'Position', 'Data'),
        'vector': PassInfo('vector', 'Vector', 'Data'),
        'render_time': PassInfo('render_time', 'Render Time', 'Data'),
        'sample_count': PassInfo('sample_count', 'Sample Count', 'Data'),
    }
    
    @staticmethod
    def get_available_passes():
        """
        Scan the current scene for available render passes.
        
        Returns:
            list: List of PassInfo objects for available passes
        """
        scene = bpy.context.scene
        
        # Check if Cycles is the active render engine
        if scene.render.engine != 'CYCLES':
            return []
        
        # Get the active view layer
        view_layer = scene.view_layers.active
        if not view_layer:
            return []
        
        cycles = view_layer.cycles
        
        available_passes = []
        
        # Check standard passes
        for pass_key, pass_info in PassManager.STANDARD_PASSES.items():
            # Create a copy of the pass info
            pass_copy = PassInfo(
                pass_info.name,
                pass_info.display_name,
                pass_info.category,
                pass_info.can_denoise
            )
            
            # Check if this pass is enabled
            if hasattr(cycles, pass_key):
                pass_copy.enabled = getattr(cycles, pass_key, False)
            elif pass_key == 'combined':
                # Combined is always available
                pass_copy.enabled = True
            else:
                # Check alternative attribute names
                alt_key = pass_key.replace('_', '')
                if hasattr(cycles, alt_key):
                    pass_copy.enabled = getattr(cycles, alt_key, False)
            
            # Always include the pass in the list (enabled or not)
            available_passes.append(pass_copy)
        
        # Check for AOV passes (custom passes)
        if hasattr(view_layer, 'aovs'):
            for aov in view_layer.aovs:
                if aov.name:
                    aov_pass = PassInfo(
                        f"aov_{aov.name}",
                        f"AOV: {aov.name}",
                        'AOV',
                        can_denoise=False
                    )
                    aov_pass.enabled = True
                    available_passes.append(aov_pass)
        
        return available_passes
    
    @staticmethod
    def get_passes_by_category(passes):
        """
        Group passes by category.
        
        Args:
            passes: List of PassInfo objects
            
        Returns:
            dict: Dictionary with category names as keys and lists of passes as values
        """
        categorized = {}
        for pass_info in passes:
            category = pass_info.category
            if category not in categorized:
                categorized[category] = []
            categorized[category].append(pass_info)
        
        # Sort categories
        category_order = ['Beauty', 'Lighting', 'Shadows', 'Denoising', 'Data', 'AOV']
        sorted_categories = {}
        for cat in category_order:
            if cat in categorized:
                sorted_categories[cat] = categorized[cat]
        
        # Add any remaining categories
        for cat, pass_list in categorized.items():
            if cat not in sorted_categories:
                sorted_categories[cat] = pass_list
        
        return sorted_categories
    
    @staticmethod
    def check_denoising_requirements():
        """
        Check if denoising requirements are met.
        
        Returns:
            tuple: (has_normal, has_albedo) - Boolean values indicating availability
        """
        scene = bpy.context.scene
        if scene.render.engine != 'CYCLES':
            return (False, False)
        
        view_layer = scene.view_layers.active
        if not view_layer:
            return (False, False)
        
        cycles = view_layer.cycles
        
        has_normal = getattr(cycles, 'denoising_normal', False)
        has_albedo = getattr(cycles, 'denoising_albedo', False)
        
        return (has_normal, has_albedo)

