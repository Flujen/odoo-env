"""How the gateways call a tool, without knowing how it is run."""

from typing import Callable

# Takes the arguments of the tool and returns what it writes, or raises a Failure
Runner = Callable[..., str]
