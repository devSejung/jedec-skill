from __future__ import annotations

from abc import ABC, abstractmethod

from ..models import ConversionArtifacts, ConvertRequest


class ConversionBackend(ABC):
    name: str

    @abstractmethod
    def convert(self, request: ConvertRequest) -> ConversionArtifacts:
        raise NotImplementedError
