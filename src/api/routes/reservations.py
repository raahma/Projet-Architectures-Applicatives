from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status

from src.api.dependencies import get_reservation_service, get_pricing_strategy
from src.api.schemas import (
    ReservationCreateRequest,
    ReservationResponse,
    CancellationResponse,
    CostEstimateRequest,
    CostEstimateResponse,
)
from src.application.services.reservation_application_service import ReservationApplicationService
from src.domain.entities.reservation import Reservation
from src.domain.exceptions import DomainException
from src.domain.services.pricing_strategy import PricingStrategy

router = APIRouter(prefix="/reservations", tags=["Réservations"])


def _to_response(r: Reservation) -> ReservationResponse:
    return ReservationResponse(
        id=r.id,
        user_id=r.user_id,
        space_id=r.space_id,
        start=r.time_slot.start,
        end=r.time_slot.end,
        status=r.status.value,
        credits_paid=float(r.credits_paid.value),
    )


@router.get("/", response_model=List[ReservationResponse], summary="Lister toutes les réservations")
def list_reservations(
    service: ReservationApplicationService = Depends(get_reservation_service),
):
    return [_to_response(r) for r in service.list_all_reservations()]


@router.post("/", response_model=ReservationResponse, status_code=status.HTTP_201_CREATED,
             summary="Créer une réservation")
def create_reservation(
    body: ReservationCreateRequest,
    service: ReservationApplicationService = Depends(get_reservation_service),
):
    try:
        reservation = service.create_reservation(
            user_id=body.user_id,
            space_id=body.space_id,
            start=body.start,
            end=body.end,
        )
        return _to_response(reservation)
    except DomainException as e:
        raise HTTPException(status_code=422, detail=str(e))


@router.get("/{reservation_id}", response_model=ReservationResponse,
            summary="Obtenir une réservation")
def get_reservation(
    reservation_id: str,
    service: ReservationApplicationService = Depends(get_reservation_service),
):
    try:
        return _to_response(service.get_reservation(reservation_id))
    except DomainException as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/{reservation_id}", response_model=CancellationResponse,
               summary="Annuler une réservation")
def cancel_reservation(
    reservation_id: str,
    service: ReservationApplicationService = Depends(get_reservation_service),
):
    try:
        refund = service.cancel_reservation(reservation_id)
        return CancellationResponse(
            reservation_id=reservation_id,
            status="cancelled",
            refund_credits=float(refund.value),
            message=f"{refund.value} crédits remboursés.",
        )
    except DomainException as e:
        raise HTTPException(status_code=422, detail=str(e))


@router.get("/users/{user_id}", response_model=List[ReservationResponse],
            summary="Réservations d'un utilisateur")
def get_user_reservations(
    user_id: str,
    service: ReservationApplicationService = Depends(get_reservation_service),
):
    try:
        return [_to_response(r) for r in service.get_user_reservations(user_id)]
    except DomainException as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/estimate", response_model=CostEstimateResponse,
             summary="Estimer le coût d'une réservation")
def estimate_cost(
    body: CostEstimateRequest,
    service: ReservationApplicationService = Depends(get_reservation_service),
    pricing: PricingStrategy = Depends(get_pricing_strategy),
):
    try:
        cost = service.estimate_cost(body.space_id, body.start, body.end)
        return CostEstimateResponse(
            space_id=body.space_id,
            start=body.start,
            end=body.end,
            estimated_credits=float(cost.value),
            pricing_strategy=pricing.name,
        )
    except DomainException as e:
        raise HTTPException(status_code=422, detail=str(e))
