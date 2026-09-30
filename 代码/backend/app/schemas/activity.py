"""活动与场景相关 Schema（流程一）。"""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field, model_validator, field_validator, field_serializer


class ActivityCreate(BaseModel):
    name: str = Field(min_length=1,max_length=200)
    type: str = Field(min_length=1,max_length=50)
    location: str = Field(max_length=200)
    start_time: datetime
    end_time: datetime
    expected_attendance: int | None = Field(default=None,ge=0)
    description: str | None = None


    @field_validator('start_time','end_time')
    @classmethod
    def utc_time(cls,value):
        return (value if value.tzinfo else value.replace(tzinfo=ZoneInfo('Asia/Shanghai'))).astimezone(timezone.utc)

    @model_validator(mode="after")
    def validate_dates(self):
        if self.end_time <= self.start_time:raise ValueError("结束时间须晚于开始时间")
        if not self.name.strip():raise ValueError("请填写活动名称")
        return self

class ActivityUpdate(ActivityCreate):
    revision: int = Field(ge=1)

class ActivityOut(BaseModel):
    revision: int
    time_basis: str
    id: str
    name: str
    type: str
    location: str
    start_time: datetime
    end_time: datetime
    status: str
    expected_attendance: int | None = None
    description: str | None = None

    @field_serializer('start_time','end_time')
    def serialize_time(self,value):
        if self.time_basis=='utc' and not value.tzinfo:value=value.replace(tzinfo=timezone.utc)
        return value.isoformat()

    model_config = {"from_attributes": True}


class SceneAreaInput(BaseModel):
    area_name: str
    area_type: str | None = None
    description: str | None = None


class SceneCreate(BaseModel):
    """场景配置（流程一·2）：MVP 场地区域用结构化文本+二维图片表示，不要求 GIS/三维模型。"""

    activity_id: str | None = None
    name: str
    description: str | None = None
    map_file_url: str | None = None
    areas: list[SceneAreaInput] = Field(default_factory=list)
    key_channels: list[str] = Field(default_factory=list)
    entrances: list[str] = Field(default_factory=list)
    key_facilities: list[str] = Field(default_factory=list)
    available_roles: list[str] = Field(default_factory=list)
    base_resources: str | None = None


class SceneOut(BaseModel):
    id: str
    activity_id: str | None
    name: str
    description: str | None
    map_file_url: str | None
    status: str

    model_config = {"from_attributes": True}


class RoleCreate(BaseModel):
    """岗位（模块2 模块清单提到但第十节接口清单未给出路径，此处补一个最小可用版本）。"""

    role_code: str
    role_name: str
    description: str | None = None
    responsibility_text: str | None = None


class RoleOut(BaseModel):
    id: str
    role_code: str
    role_name: str
    responsibility_text: str | None
    status: str

    model_config = {"from_attributes": True}
