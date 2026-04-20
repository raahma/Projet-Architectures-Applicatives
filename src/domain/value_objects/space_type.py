from enum import Enum


class SpaceType(str, Enum):
    NOMADIC_DESK = "nomadic_desk"
    MEETING_ROOM = "meeting_room"
    AV_EQUIPMENT = "av_equipment"

    @property
    def label(self) -> str:
        labels = {
            SpaceType.NOMADIC_DESK: "Bureau Nomade",
            SpaceType.MEETING_ROOM: "Salle de Réunion",
            SpaceType.AV_EQUIPMENT: "Matériel Audiovisuel",
        }
        return labels[self]

    def requires_meeting_room(self) -> bool:
        return self == SpaceType.AV_EQUIPMENT
