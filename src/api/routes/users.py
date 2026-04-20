import uuid
from decimal import Decimal
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status

from src.api.dependencies import get_reservation_service
from src.api.schemas import UserCreateRequest, UserResponse, AddCreditsRequest
from src.application.services.reservation_application_service import ReservationApplicationService
from src.domain.entities.user import User
from src.domain.value_objects.credit_amount import CreditAmount
from src.domain.exceptions import UserNotFoundException, DomainException

router = APIRouter(prefix="/users", tags=["Utilisateurs"])


def _to_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        name=user.name,
        email=user.email,
        credits_balance=float(user.credits_balance.value),
    )


@router.get("/", response_model=List[UserResponse], summary="Lister tous les utilisateurs")
def list_users(service: ReservationApplicationService = Depends(get_reservation_service)):
    users = service._users.find_all()
    return [_to_response(u) for u in users]


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED,
             summary="Créer un utilisateur")
def create_user(
    body: UserCreateRequest,
    service: ReservationApplicationService = Depends(get_reservation_service),
):
    existing = service._users.find_by_email(body.email)
    if existing:
        raise HTTPException(status_code=409, detail="Un utilisateur avec cet e-mail existe déjà.")

    user = User(
        id=str(uuid.uuid4()),
        name=body.name,
        email=body.email,
        credits_balance=CreditAmount(Decimal(str(body.initial_credits))),
    )
    service._users.save(user)
    return _to_response(user)


@router.get("/{user_id}", response_model=UserResponse, summary="Obtenir un utilisateur")
def get_user(
    user_id: str,
    service: ReservationApplicationService = Depends(get_reservation_service),
):
    try:
        user = service._users.find_by_id(user_id)
        if user is None:
            raise UserNotFoundException()
        return _to_response(user)
    except UserNotFoundException:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable.")


@router.post("/{user_id}/credits", response_model=UserResponse,
             summary="Ajouter des crédits à un utilisateur")
def add_credits(
    user_id: str,
    body: AddCreditsRequest,
    service: ReservationApplicationService = Depends(get_reservation_service),
):
    user = service._users.find_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable.")
    user.add_credits(CreditAmount(Decimal(str(body.amount))))
    service._users.save(user)
    return _to_response(user)
