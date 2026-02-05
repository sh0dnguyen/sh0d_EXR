"""
EXR Pass Exporter Add-on for Blender 5.0+

This add-on allows users to preview available render passes and create
File Output nodes in the compositor for EXR export. Includes denoising
options to select which passes should be denoised.

Author: sh0d
Version: 1.0.0
Blender: 5.0.0
"""

bl_info = {
    "name": "EXR Pass Exporter",
    "author": "sh0d",
    "version": (1, 0, 0),
    "blender": (5, 0, 0),
    "location": "Properties > Render Properties",
    "description": "Export EXR passes with denoising options. View and select passes before creating compositing nodes.",
    "category": "Render",
    "doc_url": "",
    "tracker_url": "",
}

import bpy
from . import operators
from . import ui_panel


def register():
    """Register the add-on classes with Blender."""
    operators.register()
    ui_panel.register()


def unregister():
    """Unregister the add-on classes from Blender."""
    ui_panel.unregister()
    operators.unregister()


if __name__ == "__main__":
    register()

