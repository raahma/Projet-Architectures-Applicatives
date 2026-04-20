from abc import ABC, abstractmethod
from typing import Optional, List

from src.domain.entities.user import User


class UserRepository(ABC):

    @abstractmethod
    def find_by_id(self, user_id: str) -> Optional[User]:
        ...

    @abstractmethod
    def find_by_email(self, email: str) -> Optional[User]:
        ...

    @abstractmethod
    def find_all(self) -> List[User]:
        ...

    @abstractmethod
    def save(self, user: User) -> None:
        ...

    @abstractmethod
    def delete(self, user_id: str) -> None:
        ...
