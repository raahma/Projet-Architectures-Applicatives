class DomainException(Exception):
    """Exception levée lors d'une violation d'une règle métier."""


class InsufficientCreditsException(DomainException):
    """L'utilisateur n'a pas assez de crédits pour effectuer cette réservation."""


class SpaceNotAvailableException(DomainException):
    """L'espace demandé n'est pas disponible sur ce créneau."""


class MeetingRoomRequiredException(DomainException):
    """Le matériel AV ne peut pas être réservé sans salle de réunion sur le même créneau."""


class ReservationNotFoundException(DomainException):
    """La réservation demandée n'existe pas."""


class UserNotFoundException(DomainException):
    """L'utilisateur demandé n'existe pas."""


class SpaceNotFoundException(DomainException):
    """L'espace demandé n'existe pas."""


class CancellationNotAllowedException(DomainException):
    """La réservation ne peut pas être annulée (déjà annulée ou passée)."""
