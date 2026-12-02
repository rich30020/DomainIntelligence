"""Passive subdomain data sources and their shared contract."""

from modules.sources.base import HostObservation, SourceResult, SubdomainSource
from modules.sources.crtsh_source import CRTSHSource
from modules.sources.hackertarget_source import HackerTargetSource
from modules.sources.otx_source import OTXSource

__all__ = [
    "CRTSHSource",
    "HackerTargetSource",
    "HostObservation",
    "OTXSource",
    "SourceResult",
    "SubdomainSource",
]
