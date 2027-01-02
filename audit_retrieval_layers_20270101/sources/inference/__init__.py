"""Run ReLay-LM against your own documents with the custom vLLM reader."""

from .serving.model import ReLayLM
from .serving.runtime import RelayVLLM

__all__ = ["ReLayLM", "RelayVLLM", "TrainedBankEncoder"]


def __getattr__(name):
    # Keep conversion, artifact checks and CLI help usable without Torch or vLLM.
    if name == "TrainedBankEncoder":
        from .serving.bank_builder import TrainedBankEncoder

        return TrainedBankEncoder
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
