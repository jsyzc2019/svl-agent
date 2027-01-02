"""ReLay model plugin discovered by vLLM in the driver and each worker."""

from utils.artifacts.checkpoint_names import ARCHITECTURE, LEGACY_ARCHITECTURE


def register():
    """Register by import path so model inspection does not initialize CUDA."""
    from vllm import ModelRegistry

    for name in (ARCHITECTURE, LEGACY_ARCHITECTURE):
        if name not in ModelRegistry.get_supported_archs():
            ModelRegistry.register_model(name, f"inference.vllm.model:{ARCHITECTURE}")
