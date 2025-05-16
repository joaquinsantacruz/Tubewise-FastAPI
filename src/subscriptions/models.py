from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import date, datetime
from enum import IntEnum


class AccountType(int, IntEnum):
    free = 1
    creator = 2
    teams = 3


class SubscriptionStatus(int, IntEnum):
    active = 1
    past_due = 2
    canceled = 3


class Subscription(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    account_type: AccountType
    status: SubscriptionStatus

    external_id: str = Field(unique=True)
    start_date: date
    current_period_end: date
    cancel_at_period_end: bool = False

    canceled_at: Optional[datetime] = None
    trial_end: Optional[datetime] = None

    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
