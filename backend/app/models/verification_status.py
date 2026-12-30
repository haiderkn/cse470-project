import enum


class VerificationStatus(str, enum.Enum):
    """Admin review state for clinics, providers, shelters and pet shops."""

    PENDING = "PENDING"
    VERIFIED = "VERIFIED"
    REJECTED = "REJECTED"
