"""
ClothOS virtual device subsystem.

Represents remote/scheduled compute as virtual devices for Loom's own CSP
router. This is an internal scheduling abstraction; it does not register new
GPUs with CUDA, Vulkan, PyTorch, or the host operating system.
"""

from loom.virtual_device.virtual_accelerator import (
    VirtualComputeDevice,
    VirtualAcceleratorManager,
    virtual_accelerator_manager,
)

__all__ = [
    "VirtualComputeDevice",
    "VirtualAcceleratorManager",
    "virtual_accelerator_manager",
]
