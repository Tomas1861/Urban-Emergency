import unittest
from datetime import datetime, timezone, timedelta

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.agents.base import BaseAgent
from app.core.exceptions import AgentGenerationError
from app.models.agent_run import AgentRun
from app.schemas.event import EventStructuredData, AvailableResource
from app.schemas.plan import PlanStructuredContent
from app.schemas.report import ReportStructuredContent
from app.schemas.risk_report import RiskAgentOutput
from app.schemas.task import TaskItem
from app.agents.teaching_coach import Coaching
from app.services import grounding as g
from app.services.experience_service import ExperienceDraft
from app.services.version_service import validate_task_list
import test_workbench as wb

NOW = datetime(2026, 10, 1, 20, 0, tzinfo=timezone(timedelta(hours=8)))


def event(**kw):
    base = dict(event_name='通道受阻', event_type='通道阻塞', occurred_at=datetime(2026, 7, 22, 19, 40, tzinfo=timezone(timedelta(hours=8))),
                location='东侧主通道', current_impact='通行受阻', risk_level='L2', estimated_duration_minutes=20)
    base.update(kw)
    return EventStructuredData(**base)


def plan(**kw):
    base = dict(title='预案', event_summary=dict(time='19:40', location='东侧主通道', description='受阻', impact='聚集'),
                objectives=[dict(priority=1, content='恢复东侧主通道通行')], principles=['安全第一'],
                roles=[dict(role_name='保安', responsibilities=['警戒'])],
                phases=[dict(phase_code='P1', phase_name='发现与报告', target='尽快报告', actions=['向现场指挥报告通道受阻情况']),
                        dict(phase_code='P2', phase_name='分流', target='控制聚集', actions=['设置隔离带并引导观众分流'])],
                role_requirements=[dict(role_name='保安', requirements=['熟悉通道'])],
                reporting=dict(report_to='现场指挥', frequency='发生后立即首报', required_fields=['位置']),
                escalation_conditions=['聚集加剧'], reinforcement_conditions=['人手不足'], recovery_conditions=['通道恢复'],
                termination_conditions=['秩序正常'], citations=[])
    base.update(kw)
    return PlanStructuredContent(**base)


def task(i, **kw):
    base = dict(task_id=f'TASK-00{i}', task_name='向现场指挥报告通道受阻情况', role_id='R1', role_name='保安', phase_code='P1',
                location='东侧主通道', action='向现场指挥报告通道受阻情况', trigger_condition='发现', planned_start_offset_minutes=0,
                deadline_minutes=5, required_people=1, dependencies=[], completion_criteria='指挥确认收到',
                feedback_requirement='口头', exception_action='升级', source_plan_section='P1')
    base.update(kw)
    return TaskItem(**base)


class NumbersTests(unittest.TestCase):
    def test_identifiers_and_timestamps_are_not_numbers(self):
        n = g.numbers('任务WORK-31cc53811109 在 2026-10-01T10:41:25.722574+00:00 提交，阶段P2，等级L2，共三十人，约20分钟')
        self.assertEqual(n, {'10:41', '10', '41', '30', '20'})

    def test_clock_time_and_chinese_numerals(self):
        self.assertIn('19:40', g.numbers('19点40分'))
        self.assertIn('15', g.numbers('十五分钟'))
        self.assertIn('30', g.numbers('半小时'))


class EventTests(unittest.TestCase):
    def test_example_date_and_ungrounded_numbers_are_corrected(self):
        raw = '19点40分，东侧主通道因设施故障受阻，保安反馈需要加派人员，预计影响持续20分钟左右。'
        out = event(available_resources=[AvailableResource(role='保安', quantity=0), AvailableResource(role='引导员', quantity=3)],
                    estimated_duration_minutes=45, involved_roles=['现场保安', '应急指挥人员'])
        fixed, findings = g.check_event(out, raw, now=NOW)
        self.assertIsNone(fixed.occurred_at)
        self.assertEqual(fixed.available_resources, [])
        self.assertIsNone(fixed.estimated_duration_minutes)
        self.assertTrue(any('发生时间待核实' in m for m in fixed.missing_information))
        self.assertTrue(any(f.field == 'involved_roles' and f.claim == '应急指挥人员' for f in findings))

    def test_stated_values_are_kept(self):
        raw = '2026年7月22日19点40分，东侧通道旁保安4人发现受阻，预计持续20分钟。'
        out = event(available_resources=[AvailableResource(role='保安', quantity=4)])
        fixed, findings = g.check_event(out, raw, now=NOW)
        self.assertEqual(fixed.occurred_at.strftime('%Y-%m-%d %H:%M'), '2026-07-22 19:40')
        self.assertEqual([(r.role, r.quantity) for r in fixed.available_resources], [('保安', 4)])
        self.assertEqual(fixed.estimated_duration_minutes, 20)
        self.assertFalse([f for f in findings if f.action in ('repaired', 'dropped')])


class PlanAndTaskTests(unittest.TestCase):
    def test_unsupported_number_and_missing_objective(self):
        findings = g.check_plan(plan(reporting=dict(report_to='指挥', frequency='每10分钟续报', required_fields=[])),
                                event_text='{"response_objectives": ["恢复东侧主通道通行", "核实故障类型"]}',
                                knowledge_text='', role_names={'保安'})
        self.assertTrue(any(f.field == 'reporting' and '10' in f.claim for f in findings))
        self.assertTrue(any(f.field == 'objectives' and f.claim == '核实故障类型' for f in findings))
        self.assertFalse(any(f.field == 'roles' and f.severity == 'warn' for f in findings))

    def test_supported_number_is_not_flagged(self):
        findings = g.check_plan(plan(reporting=dict(report_to='指挥', frequency='每10分钟续报', required_fields=[])),
                                event_text='要求每10分钟续报', knowledge_text='', role_names={'保安'})
        self.assertFalse(any(f.field == 'reporting' for f in findings))

    def test_task_findings(self):
        tasks = [task(1), task(2, task_name='无关的抽奖活动', action='抽奖', phase_code='P9', role_name='总指挥', dependencies=['TASK-099'])]
        findings = g.check_tasks(tasks, plan(), {'保安'})
        text = '|'.join(f'{f.field}:{f.reason}' for f in findings)
        self.assertIn('阶段代码在预案里不存在', text)
        self.assertIn('依赖的任务不存在', text)
        self.assertIn('岗位不在岗位目录中', text)
        self.assertIn('找不到对应依据', text)
        self.assertTrue(any(f.field == 'P2' and '没有任何对应任务' in f.reason for f in findings))


class TaskDependencyValidationTests(unittest.TestCase):
    def rules(self, tasks):
        return sorted((i.task_id, i.rule) for i in validate_task_list(tasks, known_role_ids={'R1'}, known_phase_codes={'P1'}))

    def test_valid_chain_has_no_issue(self):
        self.assertEqual(self.rules([task(1), task(2, dependencies=['TASK-001']), task(3, dependencies=['TASK-001', 'TASK-002'])]), [])

    def test_unknown_dependency_and_cycle_are_rejected(self):
        self.assertEqual(self.rules([task(1, dependencies=['TASK-099'])]), [('TASK-001', 'unknown_dependency')])
        cyc = self.rules([task(1, dependencies=['TASK-002']), task(2, dependencies=['TASK-001']), task(3)])
        self.assertEqual(cyc, [('TASK-001', 'dependency_cycle'), ('TASK-002', 'dependency_cycle')])


def report(**kw):
    base = dict(report_title='复盘', event_summary={}, plan_summary={},
                timeline=[dict(time='2026-10-01T10:41:25', type='发现', description='首报')],
                task_statistics=dict(total=2, completed=2, incomplete=0, cancelled=0, delayed=0, on_time=2, with_temporary_adjustment=0,
                                     planned_response_minutes=10, actual_response_minutes=5),
                role_statistics=[dict(role_name='保安', total=2, completed=2, completion_rate=1.0)],
                effective_practices=['保安首报及时，完成率100%'], problems=['聚集人数规模未知'],
                recommendations=dict(plan=['补充首报模板'], tasks=[], knowledge_base=[], teaching=[]),
                case_summary=dict(event_features=[], key_actions=[], lessons=[], applicable_conditions=[], tags=[]))
    base.update(kw)
    return ReportStructuredContent(**base)


class ReportRiskCoachExperienceTests(unittest.TestCase):
    def test_report_checks(self):
        r = report(effective_practices=['全部按时完成，无延误', '保安首报及时，完成率100%'],
                   timeline=[dict(time='2026-10-01T10:41:25', type='a', description='首报'), dict(time='2026-10-01T10:50:00', type='b', description='编造')])
        stats = r.task_statistics.model_copy(update=dict(delayed=1, on_time=1))
        findings = g.check_report(r, evidence_text='保安首报 聚集人数规模未知 补充首报模板', stats=stats, real_times={'2026-10-01T10:41:25'})
        reasons = [f.reason for f in findings]
        self.assertTrue(any('表述为全部顺利' in x for x in reasons))
        self.assertTrue(any('不是任何一条执行记录的实际时间' in x for x in reasons))
        self.assertFalse(any('100' in f.claim and '数值' in f.reason for f in findings), '完成率 1.0 写成 100% 是合法表达')

    def test_risk_phone_blocks_and_weak_citation_hints(self):
        src = [dict(id='S1', title='场地', kind='scene', content='东侧主通道 出入口 通行'), dict(id='S2', title='天气', kind='x', content='降雨 预警')]
        out = RiskAgentOutput(overview='联系 13812345678 负责', resources='无', response='无',
                              personnel=[dict(role='保安', duty='警戒')],
                              risks=[dict(name='通道受阻', area='东侧主通道', cause='设施故障', prevention='巡检', response='分流', owner='保安', deadline='活动前', source_ids=['S2'])])
        findings = g.check_risk(out, sources=src)
        self.assertTrue(g.blocking(findings))
        self.assertTrue(any(f.severity == 'info' and f.field == '通道受阻' for f in findings))

    def test_coach_rules(self):
        ok = Coaching(observations=['initial提出“先去查西侧”，方向对', '你的任务是给出批准或退回意见，目前初稿还没有形成意见'],
                      questions=['如何判断异常？'], suggestions=['不要宣称现场安全，只写待核实事项'], source_ids=['initial'])
        self.assertEqual(g.check_coach(ok, initial='先去查西侧', materials=''), [])
        bad = Coaching(observations=['initial中写到“通行已经恢复”'], questions=['你给自己打90分吗'], suggestions=['建议批准该方案', '现场已安全，可以放行'], source_ids=['initial'])
        findings = g.check_coach(bad, initial='先去查西侧', materials='')
        self.assertEqual(len(g.blocking(findings)), 2)
        self.assertTrue(any('既不在学生初稿里' in f.reason for f in findings))
        self.assertTrue(any('现场安全' in f.reason for f in findings))

    def test_experience_ghost_identifiers_block(self):
        source = dict(work_id='WORK-aaaaaaaaaaaa', history=[dict(at='2026-10-01T10:41:25.7+00:00', note='提交')], result='完成')
        good = ExperienceDraft(title='t', content='任务WORK-aaaaaaaaaaaa 于2026-10-01T10:41:25 提交', scope='s')
        self.assertEqual(g.blocking(g.check_experience(good, source)), [])
        bad = ExperienceDraft(title='t', content='任务WORK-bbbbbbbbbbbb 于2026-10-01T11:00:00 提交，用时17分钟', scope='s')
        findings = g.check_experience(bad, source)
        self.assertEqual(len(g.blocking(findings)), 2)
        self.assertTrue(any('17' in f.claim for f in findings if f.severity == 'warn'))


class Out(BaseModel):
    value: str


class GroundedAgent(BaseAgent):
    run_type = 'grounded_test'
    output_schema = Out

    def __init__(self, db, llm, verdicts):
        super().__init__(db, llm)
        self.verdicts = list(verdicts)

    def ground(self, parsed):
        return self.verdicts.pop(0)


class LLM:
    model_name = 'm'

    def complete(self, prompt):
        return '{"value": "x"}'


class ParseRobustnessTests(unittest.TestCase):
    def test_trailing_text_after_json_is_ignored(self):
        agent = GroundedAgent(None, LLM(), [])
        parsed, code, _ = agent._parse_and_validate('{"value": "x"}\n说明：以上为结果')
        self.assertEqual((parsed.value, code), ('x', ''))
        self.assertIsNone(agent._parse_and_validate('不是 JSON')[0])

    def test_plan_phase_code_is_repaired_by_alias_or_order(self):
        from app.agents.plan_generator import PlanGeneratorAgent
        base = plan().model_dump(mode='json')
        base['phases'] = [dict(p, phase_code='P1') for p in base['phases'][:1]] + [
            dict(phase_name='分流', target='控制聚集', actions=['引导'], phase_code_code='P2'),
            dict(phase_name='恢复', target='恢复通行', actions=['复验'])]
        agent = PlanGeneratorAgent(None)
        agent.allowed = {}
        import json as _json
        parsed, code, message = agent._parse_and_validate(_json.dumps(base, ensure_ascii=False))
        self.assertEqual([p.phase_code for p in parsed.phases], ['P1', 'P2', 'P3'], message)


class BaseAgentGroundingTests(unittest.TestCase):
    setUp = wb.WorkbenchTests.setUp
    tearDown = wb.WorkbenchTests.tearDown

    def test_blocking_finding_retries_then_fails_with_ungrounded_code(self):
        block = [g.Finding('t', 'f', '虚构编号', '依据里没有', 'block')]
        with Session(self.engine) as db:
            agent = GroundedAgent(db, LLM(), [block, block])
            with self.assertRaises(AgentGenerationError) as ctx:
                agent.run(business_object_type='activity', business_object_id='A', prompt='p')
            self.assertEqual(ctx.exception.code, 'UNGROUNDED_OUTPUT')
            self.assertEqual(len(agent.run_ids), 2)
            db.info.pop('agent_audit', None)

    def test_warnings_are_recorded_on_the_successful_run(self):
        warn = [g.Finding('t', 'f', '值', '需核对', 'warn')]
        with Session(self.engine) as db:
            agent = GroundedAgent(db, LLM(), [warn])
            agent.run(business_object_type='activity', business_object_id='A', prompt='p')
            self.assertEqual(agent.grounding[0]['reason'], '需核对')
            self.assertEqual(db.get(AgentRun, agent.run_ids[-1]).grounding_json[0]['claim'], '值')
            agent.attach_grounding([g.Finding('t', 'late', '后补', '生成后校验', 'info')])
            self.assertEqual(len(db.get(AgentRun, agent.run_ids[-1]).grounding_json), 2)
            db.info.pop('agent_audit', None)


if __name__ == '__main__':
    unittest.main()
