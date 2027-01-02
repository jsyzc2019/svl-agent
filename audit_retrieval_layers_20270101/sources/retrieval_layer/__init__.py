"""JAX reader and document encoder for ReLay-LM."""

__all__ = ["get_model"]


def __getattr__(name):
    # Defer JAX initialization until the model is requested.
    if name == "get_model":
        from .network.model import get_model

        return get_model
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
