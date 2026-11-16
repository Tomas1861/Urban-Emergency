"""Agent 基础设施：统一处理调用记录（第八节·3）与生成失败重试（第四节·4）。

各具体 Agent（event_analyzer / knowledge_retriever / plan_generator /
task_generator / report_generator）应继承 BaseAgent，只需实现
`build_prompt()` 与声明 `output_schema`，LLM 实际调用逻辑委托给
app.services.llm_service（本身也是桩，留待接入真实模型）。
"""
import json
import time
from dataclasses import dataclass
from typing import Generic, TypeVar

from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session

from app.core.exceptions import AgentGenerationError
from app.models.agent_run import AgentRun
from app.models._common import new_id, utcnow
from copy import deepcopy
from app.services.llm_service import LLMService
from app.services.grounding import blocking

SchemaT = TypeVar("SchemaT", bound=BaseModel)


@dataclass
class AgentInvocation:
    run_type: str
    business_object_type: str
    business_object_id: str
    prompt: str
    prompt_version: str = "v1"


class BaseAgent(Generic[SchemaT]):
    run_type: str
    output_schema: type[SchemaT]

    def __init__(self, db: Session, llm_service: LLMService | None = None):
        self.db = db
        self.llm_service = llm_service or LLMService()
        self.grounding = []

    def build_prompt(self, **kwargs) -> str:  # pragma: no cover - overridden by subclasses
        raise NotImplementedError

    def normalize(self, data):
        """校验前对模型输出做确定性的、不改变含义的修整（例如字段名多写了后缀）。默认原样返回。"""
        return data

    def ground(self, parsed) -> list:
        """输出与依据的对应校验（services/grounding.py）。子类按需覆盖；返回 Finding 列表。
        severity='block' 的发现视为输出不合格，走和格式不合格一样的重试；其余只记录、提示给人。"""
        return []

    def attach_grounding(self, findings):
        """生成之后才能做的校验（例如需要调用方上下文）：把发现并入本次最终调用记录。"""
        self.grounding = [*getattr(self, 'grounding', []), *[f.to_dict() for f in findings]]
        run_id = self.run_ids[-1] if getattr(self, 'run_ids', None) else None
        row = self.db.get(AgentRun, run_id) if run_id else None
        if row is not None:
            row.grounding_json = list(self.grounding)
            row.input_json = {**(row.input_json or {}), 'grounding_checked': True}
            from app.services.grounding_binding import sync_audit
            sync_audit(self.db, row)
            self.db.flush()

    def run(
        self,
        *,
        business_object_type: str,
        business_object_id: str,
        prompt: str,
        prompt_version: str = "v1",
        max_retries: int = 1,
    ) -> SchemaT:
        """第四节·4 生成失败处理：解析/校验失败时自动重试一次，仍失败则抛出可重试的业务异常。"""
        self.run_ids = []
        self.grounding = []
        last_error_code = "UNKNOWN_ERROR"
        last_error_message = ""
        last_raw_output = ""

        base_prompt = prompt
        for attempt in range(max_retries + 1):
            # 重试时把上一次没通过的原因告诉模型，而不是原样再问一遍（原样重试经常得到同样的错误）。
            if attempt and last_error_code in ("JSON_PARSE_FAILED", "SCHEMA_VALIDATION_FAILED", "INVALID_SOURCE", "UNGROUNDED_OUTPUT"):
                prompt = base_prompt + f"\n\n【上一次输出未通过校验：{last_error_message[:600]}】请只修正这些问题，重新输出完整的 JSON，字段名必须与给定结构完全一致。"
            run_record = AgentRun(
                id=new_id("RUN"), created_at=utcnow(),
                run_type=self.run_type,
                business_object_type=business_object_type,
                business_object_id=business_object_id,
                model_name=self.llm_service.model_name,
                prompt_version=prompt_version,
                input_json={"prompt": prompt, "attempt": attempt, **getattr(self, "trace_metadata", {})},
                status="pending",
            )
            self.run_ids.append(run_record.id)

            started = time.monotonic()
            try:
                raw_output = self.llm_service.complete(prompt)
            except Exception as exc:  # noqa: BLE001 - LLM 服务异常统一转换为生成失败
                run_record.status = "failed"
                run_record.error_message = str(exc)
                run_record.duration_ms = int((time.monotonic() - started) * 1000)
                # 业务事务由调用方决定；失败审计快照由请求清理阶段补写。
                self._record(run_record)
                last_error_code, last_error_message = "MODEL_CALL_FAILED", str(exc)
                continue

            run_record.raw_output = raw_output
            run_record.duration_ms = int((time.monotonic() - started) * 1000)

            parsed, error_code, error_message = self._parse_and_validate(raw_output)
            if parsed is not None:
                findings = self.ground(parsed)
                run_record.grounding_json = [f.to_dict() for f in findings]
                if type(self).ground is not BaseAgent.ground:
                    run_record.input_json = {**(run_record.input_json or {}), 'grounding_checked': True}
                hard = blocking(findings)
                if hard:
                    parsed, error_code = None, "UNGROUNDED_OUTPUT"
                    error_message = "输出与依据对不上：" + "；".join(f"{f.claim[:40]}（{f.reason}）" for f in hard[:3])
                else:
                    self.grounding = run_record.grounding_json
            if parsed is not None:
                run_record.status = "success"
                run_record.parsed_output_json = parsed.model_dump(mode="json")
                self._record(run_record)
                return parsed

            run_record.status = "failed"
            run_record.error_message = error_message
            self._record(run_record)
            last_error_code, last_error_message, last_raw_output = error_code, error_message, raw_output

        raise AgentGenerationError(
            code=last_error_code,
            message=last_error_message or "预案生成失败，模型输出格式不完整",
            agent_run_id=run_record.id,
            retryable=True,
        )

    def _record(self, record):
        # Never commit the caller's business transaction. Request cleanup persists
        # these snapshots after rollback if the business operation later fails.
        snapshot={c.name:deepcopy(getattr(record,c.name)) for c in AgentRun.__table__.columns}
        self.db.info.setdefault('agent_audit',[]).append(snapshot)
        self.db.add(record)
        self.db.flush()

    def _parse_and_validate(self, raw_output: str) -> tuple[SchemaT | None, str, str]:
        try:
            data = json.loads(raw_output)
        except json.JSONDecodeError as exc:
            # 模型有时在合法 JSON 后面多吐一段文字（"Extra data"）：取第一个完整对象，其余丢弃。
            try:
                data, _ = json.JSONDecoder().raw_decode(raw_output.lstrip())
            except json.JSONDecodeError:
                return None, "JSON_PARSE_FAILED", f"模型输出无法解析为JSON: {exc}"
            if not isinstance(data, dict):
                return None, "JSON_PARSE_FAILED", f"模型输出无法解析为JSON: {exc}"

        try:
            data = self.normalize(data)
            return self.output_schema.model_validate(data), "", ""
        except ValidationError as exc:
            return None, "SCHEMA_VALIDATION_FAILED", str(exc)
