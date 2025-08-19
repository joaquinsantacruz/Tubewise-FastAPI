from enum import Enum

class InviteStatus(str, Enum):
    Pending = "Pending"
    Accepted = "Accepted"
    Denied = "Denied"
    Expired = "Expired"