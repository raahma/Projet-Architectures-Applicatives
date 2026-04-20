import pytest
from datetime import datetime, timedelta
from decimal import Decimal
from unittest.mock import MagicMock

from src.domain.entities.user import User
from src.domain.entities.space import Space
from src.domain.entities.reservation import Reservation, ReservationStatus
from src.domain.value_objects.credit_amount import CreditAmount
from src.domain.value_objects.space_type import SpaceType
from src.domain.value_objects.time_slot import TimeSlot
from src.domain.services.pricing_strategy import DynamicPricingStrategy, StandardPricingStrategy
from src.domain.services.reservation_domain_service import ReservationDomainService
from src.domain.exceptions import (
    InsufficientCreditsException,
    SpaceNotAvailableException,
    MeetingRoomRequiredException,
    CancellationNotAllowedException,
)
from src.application.factories.reservation_factory import ReservationFactory
from src.application.services.reservation_application_service import ReservationApplicationService


def make_user(credits: float = 100.0) -> User:
    return User(
        id="user-1",
        name="Alice Dupont",
        email="alice@example.com",
        credits_balance=CreditAmount(Decimal(str(credits))),
    )


def make_meeting_room() -> Space:
    return Space(
        id="room-1",
        name="Salle A",
        space_type=SpaceType.MEETING_ROOM,
        base_credit_cost_per_hour=CreditAmount(Decimal("10")),
    )


def make_av_equipment() -> Space:
    return Space(
        id="av-1",
        name="Projecteur HD",
        space_type=SpaceType.AV_EQUIPMENT,
        base_credit_cost_per_hour=CreditAmount(Decimal("5")),
    )


def off_peak_slot(hours: float = 1.0) -> TimeSlot:
    start = datetime(2025, 6, 7, 14, 0)
    end = start + timedelta(hours=hours)
    return TimeSlot(start, end)


def build_service(
    user: User = None,
    space: Space = None,
    active_space_conflicts: list = None,
    active_user_reservations: list = None,
) -> tuple[ReservationApplicationService, dict]:
    user = user or make_user()
    space = space or make_meeting_room()

    mock_user_repo = MagicMock()
    mock_space_repo = MagicMock()
    mock_reservation_repo = MagicMock()

    mock_user_repo.find_by_id.return_value = user
    mock_space_repo.find_by_id.return_value = space
    mock_reservation_repo.find_active_by_space_and_slot.return_value = active_space_conflicts or []
    mock_reservation_repo.find_active_by_user_and_slot.return_value = active_user_reservations or []

    strategy = StandardPricingStrategy()
    factory = ReservationFactory(strategy)
    domain_service = ReservationDomainService()

    service = ReservationApplicationService(
        user_repo=mock_user_repo,
        space_repo=mock_space_repo,
        reservation_repo=mock_reservation_repo,
        domain_service=domain_service,
        reservation_factory=factory,
    )

    mocks = {
        "user_repo": mock_user_repo,
        "space_repo": mock_space_repo,
        "reservation_repo": mock_reservation_repo,
    }
    return service, mocks


class TestCreateReservation:

    def test_creates_reservation_and_saves(self):
        service, mocks = build_service()
        slot = off_peak_slot()

        reservation = service.create_reservation(
            user_id="user-1",
            space_id="room-1",
            start=slot.start,
            end=slot.end,
        )

        mocks["reservation_repo"].save.assert_called_once()
        mocks["user_repo"].save.assert_called_once()
        assert reservation.user_id == "user-1"
        assert reservation.space_id == "room-1"
        assert reservation.status == ReservationStatus.CONFIRMED

    def test_deducts_credits_from_user(self):
        user = make_user(credits=100.0)
        service, _ = build_service(user=user)
        slot = off_peak_slot(hours=2)

        service.create_reservation("user-1", "room-1", slot.start, slot.end)

        assert user.credits_balance.value == Decimal("80.00")

    def test_raises_if_insufficient_credits(self):
        user = make_user(credits=5.0)
        service, _ = build_service(user=user)
        slot = off_peak_slot()

        with pytest.raises(InsufficientCreditsException):
            service.create_reservation("user-1", "room-1", slot.start, slot.end)

    def test_raises_if_space_not_available(self):
        existing_reservation = MagicMock(spec=Reservation)
        service, _ = build_service(active_space_conflicts=[existing_reservation])
        slot = off_peak_slot()

        with pytest.raises(SpaceNotAvailableException):
            service.create_reservation("user-1", "room-1", slot.start, slot.end)

    def test_user_repo_queried_with_correct_id(self):
        service, mocks = build_service()
        slot = off_peak_slot()

        service.create_reservation("user-1", "room-1", slot.start, slot.end)

        mocks["user_repo"].find_by_id.assert_called_with("user-1")
        mocks["space_repo"].find_by_id.assert_called_with("room-1")

    def test_space_availability_checked_with_correct_slot(self):
        service, mocks = build_service()
        slot = off_peak_slot()

        service.create_reservation("user-1", "room-1", slot.start, slot.end)

        mocks["reservation_repo"].find_active_by_space_and_slot.assert_called_once_with(
            "room-1", TimeSlot(slot.start, slot.end)
        )


class TestCancelReservation:

    def _make_reservation(self, hours_from_now: float) -> Reservation:
        now = datetime(2025, 6, 10, 12, 0)
        start = now + timedelta(hours=hours_from_now)
        end = start + timedelta(hours=1)
        return Reservation(
            id="res-1",
            user_id="user-1",
            space_id="room-1",
            time_slot=TimeSlot(start, end),
            credits_paid=CreditAmount(Decimal("10")),
            status=ReservationStatus.CONFIRMED,
        )

    def test_full_refund_more_than_48h(self):
        reservation = self._make_reservation(hours_from_now=72)
        now = datetime(2025, 6, 10, 12, 0)

        user = make_user(credits=0.0)
        mock_user_repo = MagicMock()
        mock_user_repo.find_by_id.return_value = user
        mock_reservation_repo = MagicMock()
        mock_reservation_repo.find_by_id.return_value = reservation

        service = ReservationApplicationService(
            user_repo=mock_user_repo,
            space_repo=MagicMock(),
            reservation_repo=mock_reservation_repo,
            domain_service=ReservationDomainService(),
            reservation_factory=ReservationFactory(StandardPricingStrategy()),
        )

        refund = service.cancel_reservation("res-1", now=now)

        assert refund.value == Decimal("10.00")
        assert reservation.status == ReservationStatus.CANCELLED
        mock_user_repo.save.assert_called_once()
        assert user.credits_balance.value == Decimal("10.00")

    def test_partial_refund_between_24h_and_48h(self):
        reservation = self._make_reservation(hours_from_now=36)
        now = datetime(2025, 6, 10, 12, 0)

        user = make_user(credits=0.0)
        mock_user_repo = MagicMock()
        mock_user_repo.find_by_id.return_value = user
        mock_reservation_repo = MagicMock()
        mock_reservation_repo.find_by_id.return_value = reservation

        service = ReservationApplicationService(
            user_repo=mock_user_repo,
            space_repo=MagicMock(),
            reservation_repo=mock_reservation_repo,
            domain_service=ReservationDomainService(),
            reservation_factory=ReservationFactory(StandardPricingStrategy()),
        )

        refund = service.cancel_reservation("res-1", now=now)
        assert refund.value == Decimal("5.00")

    def test_no_refund_less_than_24h(self):
        reservation = self._make_reservation(hours_from_now=12)
        now = datetime(2025, 6, 10, 12, 0)

        user = make_user(credits=0.0)
        mock_user_repo = MagicMock()
        mock_user_repo.find_by_id.return_value = user
        mock_reservation_repo = MagicMock()
        mock_reservation_repo.find_by_id.return_value = reservation

        service = ReservationApplicationService(
            user_repo=mock_user_repo,
            space_repo=MagicMock(),
            reservation_repo=mock_reservation_repo,
            domain_service=ReservationDomainService(),
            reservation_factory=ReservationFactory(StandardPricingStrategy()),
        )

        refund = service.cancel_reservation("res-1", now=now)
        assert refund.value == Decimal("0")
        assert user.credits_balance.value == Decimal("0")

    def test_cannot_cancel_already_cancelled(self):
        reservation = self._make_reservation(hours_from_now=72)
        reservation.status = ReservationStatus.CANCELLED
        now = datetime(2025, 6, 10, 12, 0)

        mock_user_repo = MagicMock()
        mock_user_repo.find_by_id.return_value = make_user()
        mock_reservation_repo = MagicMock()
        mock_reservation_repo.find_by_id.return_value = reservation

        service = ReservationApplicationService(
            user_repo=mock_user_repo,
            space_repo=MagicMock(),
            reservation_repo=mock_reservation_repo,
            domain_service=ReservationDomainService(),
            reservation_factory=ReservationFactory(StandardPricingStrategy()),
        )

        with pytest.raises(CancellationNotAllowedException):
            service.cancel_reservation("res-1", now=now)

    def test_reservation_repo_save_called_on_cancel(self):
        reservation = self._make_reservation(hours_from_now=72)
        now = datetime(2025, 6, 10, 12, 0)

        mock_user_repo = MagicMock()
        mock_user_repo.find_by_id.return_value = make_user(credits=0.0)
        mock_reservation_repo = MagicMock()
        mock_reservation_repo.find_by_id.return_value = reservation

        service = ReservationApplicationService(
            user_repo=mock_user_repo,
            space_repo=MagicMock(),
            reservation_repo=mock_reservation_repo,
            domain_service=ReservationDomainService(),
            reservation_factory=ReservationFactory(StandardPricingStrategy()),
        )

        service.cancel_reservation("res-1", now=now)
        mock_reservation_repo.save.assert_called_once_with(reservation)
