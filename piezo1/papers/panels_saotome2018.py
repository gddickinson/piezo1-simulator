"""Every catalogued panel of Saotome et al. 2018, in printed order.

Split in two by subject so each file stays readable: Figures 1 and 2 are the
architecture, Figures 3 and 4 the pore and the contacts between domains.
"""

from __future__ import annotations

from .panels_saotome_arch import ARCHITECTURE_PANELS
from .panels_saotome_pore import PORE_PANELS

__all__ = ["SAOTOME2018_PANELS"]

SAOTOME2018_PANELS = ARCHITECTURE_PANELS + PORE_PANELS
