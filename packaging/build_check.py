"""Is this Python fit to build the portable exe?

Anaconda's numpy / scipy packages bring Intel MKL (hundreds of MB) and DLLs that exist only on the build PC, so
an exe built with them is huge and slow to start. Anaconda's *Python* itself is fine when every library comes
from the normal pip wheels (what build_exe.bat sets up in .build-conda).
"""
from __future__ import annotations

import os
import sys
from typing import Optional

CONDA_HEAVY = ("numpy-", "scipy-", "mkl-", "mkl_fft-", "mkl_random-", "intel-openmp-", "libblas-", "blas-")


def problem(prefix: Optional[str] = None) -> Optional[str]:
    """None when OK; otherwise why not (conda-installed numpy / MKL in this environment)."""
    prefix = prefix or sys.prefix
    meta = os.path.join(prefix, "conda-meta")
    if not os.path.isdir(meta):
        return None
    heavy = sorted(f.rsplit("-", 2)[0] for f in os.listdir(meta) if f.endswith(".json") and f.startswith(CONDA_HEAVY))
    if heavy:
        return ("this Anaconda environment has conda-installed " + ", ".join(dict.fromkeys(heavy)) +
                " (Intel MKL: a huge, slow-starting exe). Run build_exe.bat: it builds in a clean environment "
                "with pip wheels.")
    return None
