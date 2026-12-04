from .pr import PR
from .scorer import Detector, Match
from .templates import TemplateModel

__all__ = ["PR", "Detector", "Match", "TemplateModel"]
try:
    from importlib.metadata import PackageNotFoundError, version

    __version__ = version("rd0-jinx")
except PackageNotFoundError:  # running from a source checkout without install
    __version__ = "0+unknown"
