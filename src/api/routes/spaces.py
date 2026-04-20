import uuid
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.api.dependencies import get_reservation_service
from src.api.schemas import SpaceCreateRequest, SpaceResponse
from src.application.services.reservation_application_service import ReservationApplicationService
from src.domain.entities.space import Space
from src.domain.value_objects.credit_amount import CreditAmount
from src.domain.value_objects.space_type import SpaceType
from src.domain.exceptions import DomainException

router = APIRouter(prefix="/spaces", tags=["Espaces"])


def _to_response(space: Space) -> SpaceResponse:
    return SpaceResponse(
        id=space.id,
        name=space.name,
        space_type=space.space_type.value,
        base_credit_cost_per_hour=float(space.base_credit_cost_per_hour.value),
        description=space.description,
    )


@router.get("/", response_model=List[SpaceResponse], summary="Lister les espaces disponibles")
def list_spaces(
    space_type: Optional[str] = Query(None, description="Filtrer par type d'espace"),
    service: ReservationApplicationService = Depends(get_reservation_service),
):
    if space_type:
        try:
            st = SpaceType(space_type)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Type d'espace invalide : {space_type}")
        spaces = service._spaces.find_by_type(st)
    else:
        spaces = service._spaces.find_all()
    return [_to_response(s) for s in spaces]


@router.post("/", response_model=SpaceResponse, status_code=status.HTTP_201_CREATED,
             summary="Créer un espace")
def create_space(
    body: SpaceCreateRequest,
    service: ReservationApplicationService = Depends(get_reservation_service),
):
    try:
        space_type = SpaceType(body.space_type)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"Type d'espace invalide. Valeurs acceptées : {[t.value for t in SpaceType]}"
        )

    space = Space(
        id=str(uuid.uuid4()),
        name=body.name,
        space_type=space_type,
        base_credit_cost_per_hour=CreditAmount(Decimal(str(body.base_credit_cost_per_hour))),
        description=body.description,
    )
    service._spaces.save(space)
    return _to_response(space)


@router.get("/{space_id}", response_model=SpaceResponse, summary="Obtenir un espace")
def get_space(
    space_id: str,
    service: ReservationApplicationService = Depends(get_reservation_service),
):
    space = service._spaces.find_by_id(space_id)
    if space is None:
        raise HTTPException(status_code=404, detail="Espace introuvable.")
    return _to_response(space)
