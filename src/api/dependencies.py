import os
from functools import lru_cache

from src.infrastructure.database import init_db, DATABASE_URL
from src.infrastructure.repositories.sqlite_user_repository import SQLiteUserRepository
from src.infrastructure.repositories.sqlite_space_repository import SQLiteSpaceRepository
from src.infrastructure.repositories.sqlite_reservation_repository import SQLiteReservationRepository
from src.domain.services.reservation_domain_service import ReservationDomainService
from src.domain.services.pricing_strategy import DynamicPricingStrategy, PricingStrategy
from src.application.factories.reservation_factory import ReservationFactory
from src.application.services.reservation_application_service import ReservationApplicationService


def _get_db_url() -> str:
    return os.getenv("DATABASE_URL", DATABASE_URL)


@lru_cache(maxsize=1)
def get_pricing_strategy() -> PricingStrategy:
    return DynamicPricingStrategy()


def get_reservation_service() -> ReservationApplicationService:
    db_url = _get_db_url()
    init_db(db_url)

    user_repo = SQLiteUserRepository(db_url)
    space_repo = SQLiteSpaceRepository(db_url)
    reservation_repo = SQLiteReservationRepository(db_url)
    domain_service = ReservationDomainService()
    pricing_strategy = get_pricing_strategy()
    factory = ReservationFactory(pricing_strategy)

    return ReservationApplicationService(
        user_repo=user_repo,
        space_repo=space_repo,
        reservation_repo=reservation_repo,
        domain_service=domain_service,
        reservation_factory=factory,
    )
