import json

from pydantic import BaseModel, Field, model_validator, field_validator


class RiskSource(BaseModel):
    id: str = Field(max_length=100)
    title: str = Field(max_length=300)
    kind: str = Field(max_length=50)
    content: str = Field(max_length=12000)


class RiskContextRequest(BaseModel):
    activity_id: str | None = None
    demo_sources: list[RiskSource] = Field(default_factory=list, max_length=30)
    demo_activity: dict = Field(default_factory=dict)

    @model_validator(mode="after")
    def require_source(self):
        if not self.activity_id and not self.demo_sources:
            raise ValueError("请选择已有活动或提供展示活动资料")
        return self


class RiskGenerateRequest(RiskContextRequest):
    instructions: str = Field(default="", max_length=12000)
    current_draft: dict | None = None

    @field_validator("current_draft")
    @classmethod
    def validate_current_draft(cls, draft):
        if draft is None:
            return draft
        if len(json.dumps(draft, ensure_ascii=False)) > 60000:
            raise ValueError("现有草稿过长，请缩减到 60000 字符以内")
        for key in ("name", "recipient", "organizer", "location", "start", "end", "commander", "contact", "compiler", "reviewer", "attachments"):
            if key in draft and not isinstance(draft[key], str):
                raise ValueError(f"{key} 必须为文本")
        count = draft.get("audience")
        if count not in (None, ""):
            if isinstance(count, bool) or not str(count).isdigit():
                raise ValueError("观众人数须为非负整数")
        personnel = draft.get("personnel", [])
        if not isinstance(personnel, list) or len(personnel) > 50:
            raise ValueError("岗位清单格式不正确或超过 50 项")
        for person in personnel:
            if not isinstance(person, dict) or not isinstance(person.get("role"), str):
                raise ValueError("每个岗位必须有名称")
            for key in ("leader", "contact", "duty"):
                if key in person and not isinstance(person[key], str):
                    raise ValueError("岗位负责人、联系方式及职责必须为文本")
            count = person.get("count")
            if count not in (None, "") and (isinstance(count, bool) or not str(count).isdigit()):
                raise ValueError("岗位人数须为非负整数")
        return draft


class SuggestedPersonnel(BaseModel):
    role: str = Field(min_length=1, max_length=100)
    duty: str = Field(min_length=1, max_length=1500)


class GeneratedRisk(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    area: str = Field(min_length=1, max_length=500)
    cause: str = Field(min_length=1, max_length=2000)
    prevention: str = Field(min_length=1, max_length=3000)
    response: str = Field(min_length=1, max_length=3000)
    owner: str = Field(min_length=1, max_length=300)
    deadline: str = Field(min_length=1, max_length=200)
    source_ids: list[str] = Field(min_length=1, max_length=15)


class RiskAgentOutput(BaseModel):
    overview: str = Field(min_length=1, max_length=4000)
    resources: str = Field(min_length=1, max_length=4000)
    response: str = Field(min_length=1, max_length=5000)
    personnel: list[SuggestedPersonnel] = Field(min_length=1, max_length=20)
    risks: list[GeneratedRisk] = Field(min_length=1, max_length=20)
    missing_information: list[str] = Field(default_factory=list, max_length=40)
