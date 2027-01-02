"""Select the CPU backend that supports mixed-precision projections in JAX 0.8.0."""

import os
from importlib.metadata import version

# XNNPACK in this version cannot accumulate BF16 inputs in FP32 for some
# projection shapes. This flag only affects CPU execution in the test process.
flags = os.environ.get("XLA_FLAGS", "")
if version("jaxlib") == "0.8.0" and "--xla_cpu_use_xnnpack" not in flags:
    os.environ["XLA_FLAGS"] = f"{flags} --xla_cpu_use_xnnpack=false".strip()
