"""Oct 7 review regressions: synthetic records, in-memory DB, no external model."""
import io
import json
import unittest
from unittest.mock import patch
from datetime import datetime, timezone
from docx import Document
from pypdf import PdfReader
from sqlalchemy.orm import Session
from app.models.agent_run import AgentRun
from app.models.event import Event
from app.models.report import Report, ReportVersion
from app.models.preparation import PreparationVersion
from app.models.teaching import TeachingSession, TeachingSeat, TeachingLearning
from app.models.workspace import Experience, WorkItem
from app.schemas.report import ReportStructuredContent, TaskStatistics, Recommendations, CaseSummary, TimelineEntry
from app.services.export_service import render_report_markdown
from app.services.version_service import validate_report_timeline
from app.services.report_time import report_timestamps_in, report_time_key
from app.services.grounding import Finding, check_report
import test_workbench as wb
import test_teaching as teaching

def report():
    return ReportStructuredContent(report_title='模拟报告',event_summary={'description':'EVENT_MARKER_事件概况'},
        plan_summary={'summary':'PLAN_MARKER_方案摘要'},task_statistics=TaskStatistics(),recommendations=Recommendations(),
        case_summary=CaseSummary(lessons=['LESSON_MARKER_需补充证据'],applicable_conditions=['SCOPE_MARKER_仅课堂模拟']))

class ReportTimeTests(unittest.TestCase):
    def test_shanghai_utc_and_other_offset_are_same_instant(self):
        times=['2026-10-07T14:00:00','2026-10-07T14:00:00+08:00','2026-10-07T06:00:00Z','2026-10-07T02:00:00-04:00']
        rows=[TimelineEntry(time=t,type='发现',description='相同时间点') for t in times]
        kept,dropped=validate_report_timeline(rows,window_start=datetime(2026,10,7,5,tzinfo=timezone.utc),window_end=datetime(2026,10,7,7,tzinfo=timezone.utc))
        self.assertEqual((len(kept),dropped),(4,0))
        r=report();r.timeline=rows
        findings=check_report(r,evidence_text='',stats=r.task_statistics,real_times=report_timestamps_in('来源 2026-10-07T06:00:00.123+00:00'))
        self.assertFalse(any(f.field=='timeline' for f in findings))
    def test_cross_day_outside_window_and_relative_text(self):
        rows=[TimelineEntry(time=t,type='处置',description='测试') for t in ['2026-10-08T00:30:00','2026-10-08T03:00:00','随后核查']]
        kept,dropped=validate_report_timeline(rows,window_start=datetime(2026,10,7,16,tzinfo=timezone.utc),window_end=datetime(2026,10,7,17,tzinfo=timezone.utc))
        self.assertEqual([r.time for r in kept],['2026-10-08T00:30:00','随后核查']);self.assertEqual(dropped,1)
        self.assertIsNone(report_time_key('2026-13-08T03:00:00'))
    def test_clock_label_with_different_offset_does_not_falsely_match(self):
        r=report();r.timeline=[TimelineEntry(time='2026-10-07T14:00:00+08:00',type='处置',description='待核对')]
        f=check_report(r,evidence_text='',stats=r.task_statistics,real_times=report_timestamps_in('2026-10-07T14:00:00Z'))
        self.assertTrue(any(x.field=='timeline' for x in f))

class ReviewAPITests(unittest.TestCase):
    setUp=wb.WorkbenchTests.setUp
    tearDown=wb.WorkbenchTests.tearDown
    call=teaching.TeachingTests.call
    classroom=teaching.TeachingTests.classroom

    def test_report_prompt_preserves_sqlite_utc_evidence(self):
        from app.models.plan import Plan,PlanVersion
        from app.models.task import Task,TaskExecution
        from app.models.activity import Role
        from test_grounding import plan
        with Session(self.engine) as db:
            db.add(Role(id='RT',role_code='security',role_name='保安'))
            db.add(Event(id='TIME-E',activity_id='A',event_name='时间证据',status='EVENT_CLOSED'))
            db.add(Plan(id='TIME-P',event_id='TIME-E',status='confirmed',current_version_id='TIME-V'))
            db.add(PlanVersion(id='TIME-V',plan_id='TIME-P',version_number=1,source_type='manual_edit',structured_content_json=plan().model_dump(mode='json')))
            db.add(Task(id='TIME-T',plan_id='TIME-P',plan_version_id='TIME-V',task_code='T1',task_name='核查',role_id='RT',phase_code='P1',action_text='核查',completion_criteria='留证'))
            db.add(TaskExecution(task_id='TIME-T',status='completed',actual_start_time=datetime(2026,10,7,6,tzinfo=timezone.utc),actual_end_time=datetime(2026,10,7,6,5,tzinfo=timezone.utc)))
            db.commit()
        with patch('app.agents.report_generator.ReportGeneratorAgent.generate',return_value=report()) as generate:
            response=self.clients['dispatch'].post('/api/events/TIME-E/generate-report',json={})
        self.assertEqual(response.status_code,200,response.text)
        records=json.loads(generate.call_args.kwargs['tasks_json'])
        self.assertEqual(records[0]['actual_start_time'],'2026-10-07T06:00:00+00:00')
        self.assertEqual(records[0]['actual_end_time'],'2026-10-07T06:05:00+00:00')
        self.assertTrue(json.loads(generate.call_args.kwargs['version_history_json'])[0]['at'].endswith('+00:00'))

    def test_grounding_actual_schema_failed_runs_empty_checks_and_chain(self):
        with Session(self.engine) as db:
            for status,findings,metadata in [
                ('success',[Finding('event_analysis','a','x','修正',action='repaired').to_dict(),Finding('event_analysis','b','x','删除',action='dropped').to_dict(),Finding('event_analysis','c','x','阻断',severity='block').to_dict()],{}),
                ('failed',[Finding('event_analysis','c','x','阻断',severity='block').to_dict()],{}),
                ('success',[],{'grounding_checked':True}),('success',[],{}),('failed',[],{})]:
                db.add(AgentRun(run_type='event_analysis',business_object_type='activity',business_object_id='A',status=status,grounding_json=findings,input_json=metadata,duration_ms=1000))
            for typ in ['plan_generation','task_generation','report_generation']:
                db.add(AgentRun(run_type=typ,business_object_type='activity',business_object_id='A',status='success',duration_ms=2000))
            db.commit()
        data=self.clients['admin'].get('/api/insights/summary?activity_id=A').json()['data'];g=data['grounding']
        self.assertEqual((g['checked_runs'],g['checked_failed_runs'],g['unknown_check_runs']),(3,1,5))
        self.assertEqual(g['total_findings'],4);self.assertEqual(g['actions'],{'flag':2,'repaired':1,'dropped':1,'unknown':0})
        self.assertEqual(g['severities']['block'],2);self.assertIsNone(data['chain']['machine_seconds'])

    def seed_learning(self,session_id):
        with Session(self.engine) as db:
            s=db.get(TeachingSession,session_id);s.status='published'
            for seat in db.query(TeachingSeat).filter_by(session_id=session_id):
                db.add(TeachingLearning(session_id=session_id,user_id=seat.user_id,initial='现场材料不足，需要核对来源',final='维持限制并报告缺口，不认定现场安全',reason='缺少证据，暂缓处置并继续补证',history=[dict(action='提交独立判断',at='2026-10-07T00:00:00Z',note='根据材料保留未知')]))
            db.commit()

    def test_hold_requires_all_students_evidence_teacher_and_freezes_unfinished_work(self):
        t,s,users=self.classroom();b=self.base;self.seed_learning(s['id']);d=self.call(t,'GET',b)
        payload=dict(action='debrief',outcome='hold',revision=d['revision'],summary='证据不足，继续维持通道限制并补充现场核查',evidence_ids=[d['actions'][0]['id']])
        self.assertEqual(users['dispatch'].post(b+'/control',json=payload).status_code,403)
        self.assertEqual(t.post(b+'/control',json={**payload,'evidence_ids':['other-class-record']}).json()['code'],'INVALID_EVIDENCE')
        self.assertEqual(t.post(b+'/control',json={**payload,'summary':'不足'}).json()['code'],'CONCLUSION_REQUIRED')
        with Session(self.engine) as db:
            learner=db.query(TeachingLearning).filter_by(session_id=s['id']).first();saved=learner.final;learner.final='';db.commit()
        self.assertEqual(t.post(b+'/control',json=payload).json()['code'],'INCOMPLETE_FLOW')
        with Session(self.engine) as db:
            learner=db.query(TeachingLearning).filter_by(session_id=s['id']).first();learner.final=saved
            seat=db.query(TeachingSeat).filter_by(session_id=s['id'],seat='security').one()
            db.add(WorkItem(id='HELD',activity_id=s['activity_id'],assignee_id=seat.user_id,created_by='admin',title='待核查任务',completion_criteria='留证',status='assigned'));db.commit()
        self.call(t,'POST',b+'/control',payload)
        self.assertEqual(t.post(b+'/control',json=payload).status_code,409)
        d=self.call(t,'GET',b);self.assertEqual(d['status'],'debrief');self.assertEqual(d['scenario']['debrief_outcome']['outcome'],'hold')
        self.assertTrue(any(not g['done'] for g in d['progress']))
        with Session(self.engine) as db:self.assertEqual(db.get(WorkItem,'HELD').status,'assigned')
        self.assertEqual(users['security'].post('/api/workbench/tasks/HELD/action',json=dict(action='start',revision=1,note='课堂结束后尝试开始')).status_code,409)

    def test_no_experience_keeps_independent_review_and_rejects_pending_candidates(self):
        t,s,users=self.classroom();b=self.base;self.seed_learning(s['id'])
        with Session(self.engine) as db:
            db.add(PreparationVersion(activity_id=s['activity_id'],number=1,snapshot={'approval':{'reviewer':'synthetic-independent-review'}}))
            for seat in db.query(TeachingSeat).filter_by(session_id=s['id']):
                if seat.seat not in ('security','cleaning'):continue
                w=WorkItem(activity_id=s['activity_id'],assignee_id=seat.user_id,created_by='admin',title='已验收测试任务',completion_criteria='有依据',status='accepted');db.add(w);db.flush()
                db.add(Experience(activity_id=s['activity_id'],work_id=w.id,author_id='knowledge',title='不宜复用',content='证据不足以推广',scope='测试',status='rejected'))
            db.commit()
        d=self.call(t,'GET',b);p=dict(action='debrief',revision=d['revision'],outcome='no_reusable_experience',summary='本轮候选依赖未核实假设，审核后不予复用',evidence_ids=[d['actions'][0]['id']])
        self.assertEqual(t.post(b+'/control',json={**p,'outcome':'completed'}).json()['code'],'INCOMPLETE_FLOW')
        with Session(self.engine) as db:exp=db.query(Experience).filter_by(activity_id=s['activity_id']).first();exp.status='candidate';db.commit()
        self.assertEqual(t.post(b+'/control',json=p).json()['code'],'EXPERIENCE_UNRESOLVED')
        with Session(self.engine) as db:exp=db.query(Experience).filter_by(activity_id=s['activity_id']).first();exp.status='rejected';db.commit()
        self.call(t,'POST',b+'/control',p)
        with Session(self.engine) as db:self.assertEqual({x.status for x in db.query(Experience).filter_by(activity_id=s['activity_id'])},{'rejected'})
        self.assertEqual(self.call(users['knowledge'],'GET',b)['scenario']['debrief_outcome']['outcome'],'no_reusable_experience')

    def test_old_structured_report_exports_all_sections_without_mutating_version(self):
        r=report();content=r.model_dump(mode='json')
        with Session(self.engine) as db:
            db.add(Event(id='EXPORT-E',activity_id='A',event_name='模拟事件'))
            db.add(Report(id='EXPORT-R',event_id='EXPORT-E',title='模拟报告',status='draft',current_version_id='EXPORT-V'))
            db.add(ReportVersion(id='EXPORT-V',report_id='EXPORT-R',version_number=1,structured_content_json=content,markdown_content='旧版不完整正文'));db.commit()
        md=render_report_markdown(r)
        for marker in ['EVENT_MARKER','PLAN_MARKER','LESSON_MARKER','SCOPE_MARKER']:self.assertIn(marker,md)
        for fmt in ['docx','pdf']:
            response=self.clients['reviewer'].get('/api/reports/EXPORT-R/export?format='+fmt);self.assertEqual(response.status_code,200)
            if fmt=='docx':text='\n'.join(p.text for p in Document(io.BytesIO(response.content)).paragraphs)
            else:text='\n'.join(p.extract_text() for p in PdfReader(io.BytesIO(response.content)).pages)
            for marker in ['EVENT_MARKER','PLAN_MARKER','LESSON_MARKER','SCOPE_MARKER','EXPORT-V','尚未审核确认']:self.assertIn(marker,text)
        with Session(self.engine) as db:
            self.assertEqual(db.get(ReportVersion,'EXPORT-V').markdown_content,'旧版不完整正文')
            self.assertEqual(db.get(ReportVersion,'EXPORT-V').structured_content_json,content)
            self.assertEqual(db.get(Report,'EXPORT-R').status,'draft')
