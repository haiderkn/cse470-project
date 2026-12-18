from app.views.auth import CamelModel


class MapClinicResponse(CamelModel):
    id: int
    name: str
    address: str
    area: str
    phone: str | None
    latitude: float
    longitude: float
    distance_km: float | None
    open_now: bool
    is_24_hours: bool
    has_emergency: bool
    today_hours: str
