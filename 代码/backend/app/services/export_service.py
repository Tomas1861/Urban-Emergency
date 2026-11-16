"""预案/复盘报告导出服务（模块5·6·8：导出Word或PDF）。"""
import os
import uuid

from docx import Document as DocxDocument
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

from app.core.config import get_settings
from app.schemas.plan import PlanStructuredContent
from app.schemas.report import ReportStructuredContent

# reportlab 自带的 CID 字体，覆盖中日韩文字，不需要额外打包 ttf 字体文件。
_CJK_FONT = "STSong-Light"
pdfmetrics.registerFont(UnicodeCIDFont(_CJK_FONT))


def render_plan_markdown(plan: PlanStructuredContent) -> str:
    """将结构化预案渲染为 Markdown，供预览/导出使用（第四节·2 九部分结构）。"""
    lines = [f"# {plan.title}", ""]
    lines += ["## 第一部分：事件概况", plan.event_summary.description,
              f"时间：{plan.event_summary.time}  地点：{plan.event_summary.location}  影响：{plan.event_summary.impact}", ""]
    lines += ["## 第二部分：处置目标"]
    lines += [f"{o.priority}. {o.content}" for o in plan.objectives] + [""]
    lines += ["## 第三部分：响应原则"]
    lines += [f"- {p}" for p in plan.principles] + [""]
    lines += ["## 第四部分：组织与职责"]
    for r in plan.roles:
        lines.append(f"### {r.role_name}")
        lines += [f"- {item}" for item in r.responsibilities]
    lines.append("")
    lines += ["## 第五部分：处置流程"]
    for ph in plan.phases:
        lines.append(f"### {ph.phase_code} {ph.phase_name}（目标：{ph.target}）")
        lines += [f"- {a}" for a in ph.actions]
    lines.append("")
    lines += ["## 第六部分：岗位处置要求"]
    for rr in plan.role_requirements:
        lines.append(f"### {rr.role_name}")
        lines += [f"- {req}" for req in rr.requirements]
    lines.append("")
    lines += ["## 第七部分：信息报告机制",
               f"报告人->{plan.reporting.report_to}，频率：{plan.reporting.frequency}",
               f"必报字段：{'、'.join(plan.reporting.required_fields)}", ""]
    lines += ["## 第八部分：升级、恢复与终止条件"]
    lines += [f"- 升级条件：{c}" for c in plan.escalation_conditions]
    lines += [f"- 增援条件：{c}" for c in plan.reinforcement_conditions]
    lines += [f"- 恢复条件：{c}" for c in plan.recovery_conditions]
    lines += [f"- 终止条件：{c}" for c in plan.termination_conditions]
    lines.append("")
    lines += ["## 第九部分：知识引用"]
    lines += [f"- {c.document_title}（{c.section or '全文'}）" for c in plan.citations]
    return "\n".join(lines)


def render_report_markdown(report: ReportStructuredContent) -> str:
    """将结构化复盘报告渲染为 Markdown（第七节·4 八部分结构）。"""
    lines = [f"# {report.report_title}", ""]
    labels = {'event_name':'事件名称','event_type':'事件类型','time':'时间','occurred_at':'发生时间',
              'location':'地点','description':'概况','impact':'影响','current_impact':'当前影响',
              'title':'名称','version':'版本','objectives':'目标','key_measures':'主要措施',
              'summary':'摘要','response_level':'响应级别','risk_level':'风险等级'}
    def items(value, prefix=''):
        if isinstance(value, dict):
            return [line for key, v in value.items() for line in items(v, prefix+labels.get(key,key)+'：')] or ['- '+prefix+'未提供']
        if isinstance(value, list):
            return [line for v in value for line in items(v, prefix)] or ['- '+prefix+'未提供']
        return ['- '+prefix+(str(value) if value not in (None, '') else '未提供')]
    lines += ['## 第一部分：事件概况', *items(report.event_summary), '']
    lines += ['## 第二部分：采用方案摘要', *items(report.plan_summary), '']
    lines += ["## 第三部分：应急处置时间线"]
    lines += [f"- {t.time} [{t.type}] {t.description}" for t in report.timeline] + [""]
    stats = report.task_statistics
    lines += ["## 第四部分：岗位任务执行情况",
              f"任务总数：{stats.total}，已完成：{stats.completed}，未完成：{stats.incomplete}，"
              f"已取消：{stats.cancelled}，延误：{stats.delayed}", ""]
    lines += [f"按时完成：{stats.on_time}，临时调整：{stats.with_temporary_adjustment}",
              f"计划响应（分钟）：{stats.planned_response_minutes if stats.planned_response_minutes is not None else '未记录'}；"
              f"实际响应（分钟）：{stats.actual_response_minutes if stats.actual_response_minutes is not None else '未记录'}", '']
    for rs in report.role_statistics:
        lines.append(f"- {rs.role_name}：{rs.completed}/{rs.total}（完成率 {rs.completion_rate:.0%}）")
    lines.append("")
    lines += ["## 第五部分：有效做法"] + [f"- {p}" for p in report.effective_practices] + [""]
    lines += ["## 第六部分：存在问题"] + [f"- {p}" for p in report.problems] + [""]
    lines += ["## 第七部分：改进建议"]
    lines += [f"- 【预案】{r}" for r in report.recommendations.plan]
    lines += [f"- 【任务】{r}" for r in report.recommendations.tasks]
    lines += [f"- 【知识库】{r}" for r in report.recommendations.knowledge_base]
    lines += [f"- 【教学】{r}" for r in report.recommendations.teaching]
    lines += ['', '## 第八部分：案例沉淀与适用边界']
    for field, label in [('event_features','事件特征'),('key_actions','关键行动'),('lessons','经验教训'),('applicable_conditions','适用条件'),('tags','标签')]:
        lines += [f'### {label}', *items(getattr(report.case_summary,field)), '']
    return "\n".join(lines)


class ExportService:
    def __init__(self):
        settings = get_settings()
        self.storage_dir = settings.storage_dir
        os.makedirs(self.storage_dir, exist_ok=True)

    def export_markdown_to_docx(self, *, title: str, markdown_content: str) -> str:
        """将 Markdown 正文按行粗略映射为 Word 段落/标题，返回生成文件路径。"""
        doc = DocxDocument()
        doc.add_heading(title, level=0)

        for line in markdown_content.splitlines():
            stripped = line.strip()
            if not stripped:
                doc.add_paragraph()
                continue
            if stripped.startswith("### "):
                doc.add_heading(stripped[4:], level=3)
            elif stripped.startswith("## "):
                doc.add_heading(stripped[3:], level=2)
            elif stripped.startswith("# "):
                doc.add_heading(stripped[2:], level=1)
            elif stripped.startswith(("- ", "* ")):
                doc.add_paragraph(stripped[2:], style="List Bullet")
            else:
                doc.add_paragraph(stripped)

        file_path = os.path.join(self.storage_dir, f"{uuid.uuid4().hex}.docx")
        doc.save(file_path)
        return file_path

    def export_markdown_to_pdf(self, *, title: str, markdown_content: str) -> str:
        """将 Markdown 正文按行粗略映射为 PDF 标题/段落/项目符号，返回生成文件路径。
        逐行映射规则与 export_markdown_to_docx 保持一致，避免两种导出格式各写一套解析逻辑。"""
        from xml.sax.saxutils import escape

        file_path = os.path.join(self.storage_dir, f"{uuid.uuid4().hex}.pdf")
        doc = SimpleDocTemplate(
            file_path, pagesize=A4,
            leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=18 * mm,
        )
        base = dict(fontName=_CJK_FONT, leading=16)
        styles = {
            "title": ParagraphStyle("title", fontSize=18, spaceAfter=14, **base),
            "h1": ParagraphStyle("h1", fontSize=15, spaceBefore=10, spaceAfter=8, **base),
            "h2": ParagraphStyle("h2", fontSize=13, spaceBefore=8, spaceAfter=6, **base),
            "h3": ParagraphStyle("h3", fontSize=12, spaceBefore=6, spaceAfter=4, **base),
            "body": ParagraphStyle("body", fontSize=10.5, spaceAfter=4, **base),
            "bullet": ParagraphStyle("bullet", fontSize=10.5, spaceAfter=2, leftIndent=12 * mm, bulletIndent=4 * mm, **base),
        }

        story = [Paragraph(escape(title), styles["title"])]
        for line in markdown_content.splitlines():
            stripped = line.strip()
            if not stripped:
                story.append(Spacer(1, 4))
                continue
            if stripped.startswith("### "):
                story.append(Paragraph(escape(stripped[4:]), styles["h3"]))
            elif stripped.startswith("## "):
                story.append(Paragraph(escape(stripped[3:]), styles["h2"]))
            elif stripped.startswith("# "):
                story.append(Paragraph(escape(stripped[2:]), styles["h1"]))
            elif stripped.startswith(("- ", "* ")):
                story.append(Paragraph("• " + escape(stripped[2:]), styles["bullet"]))
            else:
                story.append(Paragraph(escape(stripped), styles["body"]))

        doc.build(story)
        return file_path
