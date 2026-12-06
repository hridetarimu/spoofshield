from pydantic import BaseModel, Field


class MessageRequest(BaseModel):
    sender: str = Field(
        min_length=1,
        max_length=100
    )

    message: str = Field(
        min_length=1,
        max_length=10000
    )


class ReportRequest(BaseModel):
    reason: str = Field(
        default="Suspicious message",
        min_length=1,
        max_length=500
    )


class SettingRequest(BaseModel):
    value: str
