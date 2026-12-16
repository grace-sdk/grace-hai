"""grace-hai — the GRACE viewer: a GRACE agent's reasoning in the browser,
and the controls to steer it where the agent allows.

A client of the trail. The viewer runs as its own process on the agent's
store file: it reads the records every GRACE composition writes (the
reasoning graph of each decision, guard notices, the recorded observations,
the run's status) and steers by writing command rows that the agent's
`grace.steering.CommandPoller` picks up. Agent and viewer never hold a
reference to each other; nothing in the SDK imports this package.

    python -m grace_hai run.db            # watch (and steer) a store file
    launch_viewer("run.db")               # the same, from an agent script

Public API: `WebInterface` (the window), `launch_viewer`, `DisplayStartupError`.
The built-in reasoning views are at `grace_hai.views`, the `ReasoningView`
protocol for your own at `grace_hai.component_protocols`.
"""

try:
    from grace_hai._version import __version__ as __version__
except ImportError:  # bare source tree without build/install
    __version__ = "0.0.0+unknown"

from grace_hai.launch import launch_viewer as launch_viewer
from grace_hai.web_interface import DisplayStartupError as DisplayStartupError
from grace_hai.web_interface import WebInterface as WebInterface

__all__ = ["DisplayStartupError", "WebInterface", "__version__", "launch_viewer"]
