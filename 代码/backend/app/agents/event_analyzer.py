"""事件分析Agent（流程二·1 方式B：自然语言录入 → 结构化事件）。"""
from app.agents.base import BaseAgent
from app.schemas.event import EventStructuredData
from app.services.grounding import check_event

PROMPT_VERSION = "event_analyzer.v2"

_JSON_SKELETON = """{
  "event_name": "string",
  "event_type": "string",
  "occurred_at": null,
  "location": "string",
  "risk_level": "L2",
  "current_impact": "string",
  "estimated_duration_minutes": null,
  "affected_areas": ["string"],
  "involved_roles": ["string"],
  "available_resources": [{"role": "string", "quantity": 1}],
  "response_objectives": ["string"],
  "missing_information": ["string"]
}"""

_PROMPT_TEMPLATE = """你是重大演绎活动应急指挥系统的事件分析助手。
请将以下自然语言描述的突发事件，转换为结构化 JSON。

必须严格按下面的 JSON 结构输出（字段名、层级、类型都不能更改，occurred_at 用 ISO8601 格式）：
{json_skeleton}

事件描述：
{raw_text}

只提取描述里明确写出的信息：
- 描述没有给出的人数、持续时间不要猜，也不要沿用上面骨架里的示例值；时长没有就写 null，不确定的写进 missing_information。
- 今天（录入日）是 {today}。仅当描述有明确日期或今天/昨天等相对日期及明确时刻时填写 occurred_at；其余填 null，并在 missing_information 标明“发生时间待核实”，不要用录入时间代替。
- available_resources 只写描述里明确给出数量的岗位；没有数量就不要列。

只输出 JSON，不要输出其他说明文字，不要用 markdown 代码块包裹。
"""


class EventAnalyzerAgent(BaseAgent[EventStructuredData]):
    run_type = "event_analysis"
    output_schema = EventStructuredData

    def build_prompt(self, *, raw_text: str, reference_time=None) -> str:
        from datetime import datetime
        from app.services.grounding import LOCAL_TZ
        return _PROMPT_TEMPLATE.format(json_skeleton=_JSON_SKELETON, raw_text=raw_text, today=(reference_time or datetime.now(LOCAL_TZ)).astimezone(LOCAL_TZ).strftime("%Y-%m-%d"))

    def analyze(self, *, event_id: str, raw_text: str, reference_time=None) -> EventStructuredData:
        prompt = self.build_prompt(raw_text=raw_text, reference_time=reference_time)
        structured = self.run(
            business_object_type="event",
            business_object_id=event_id,
            prompt=prompt,
            prompt_version=PROMPT_VERSION,
        )
        # 提示词里的示例日期、原文没有的人数都可能被模型原样带出，这里按原文纠正并留痕。
        structured, findings = check_event(structured, raw_text, now=reference_time)
        self.attach_grounding(findings)
        return structured
