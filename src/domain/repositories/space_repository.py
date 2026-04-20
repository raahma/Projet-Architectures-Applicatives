from abc import ABC, abstractmethod
from typing import Optional, List

from src.domain.entities.space import Space
from src.domain.value_objects.space_type import SpaceType


class SpaceRepository(ABC):

    @abstractmethod
    def find_by_id(self, space_id: str) -> Optional[Space]:
        ...

    @abstractmethod
    def find_all(self) -> List[Space]:
        ...

    @abstractmethod
    def find_by_type(self, space_type: SpaceType) -> List[Space]:
        ...

    @abstractmethod
    def save(self, space: Space) -> None:
        ...

    @abstractmethod
    def delete(self, space_id: str) -> None:
        ...
