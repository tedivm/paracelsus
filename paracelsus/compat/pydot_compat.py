"""Compatibility layer for pydot v3 and v4."""

import pydot
from packaging import version
from pydot import Dot, Edge, Node

PYDOT_VERSION: version.Version = version.parse(pydot.__version__)
PYDOT_V4: bool = PYDOT_VERSION.major >= 4

__all__ = ["PYDOT_V4", "PYDOT_VERSION", "Dot", "Edge", "Node"]
