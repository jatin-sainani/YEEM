from datetime import datetime

from pydantic import BaseModel, Field


class ParticipantInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    splitwise_user_id: str | None = None
    is_self: bool = False


class DraftItemInput(BaseModel):
    transaction_id: int
    name: str = Field(min_length=1, max_length=200)
    qty: float = Field(default=1.0, gt=0)
    unit_price: float = Field(gt=0)
    participant_names: list[str] = Field(default_factory=list)


class SplitDraftGenerateRequest(BaseModel):
    transaction_ids: list[int] | None = None
    group_id: str = Field(default="default", max_length=64)
    participants: list[ParticipantInput]
    items: list[DraftItemInput] = Field(default_factory=list)


class AllocationResponse(BaseModel):
    participant_name: str
    participant_splitwise_user_id: str | None
    share_amount: float
    split_item_id: int | None


class SplitItemResponse(BaseModel):
    id: int
    name: str
    qty: float
    unit_price: float
    total_price: float


class SplitDraftResponse(BaseModel):
    id: int
    transaction_id: int
    mode: str
    group_id: str
    status: str
    total_amount: float
    created_at: datetime
    items: list[SplitItemResponse]
    allocations: list[AllocationResponse]


class SplitPushRequest(BaseModel):
    approve: bool = False


class SplitPushResponse(BaseModel):
    draft_id: int
    status: str
    splitwise_expense_id: str
