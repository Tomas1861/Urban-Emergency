from app.models.teaching import TeachingSession,TeachingSeat
from app.core.exceptions import BusinessError
from copy import deepcopy
from app.services.teaching_scenarios import SCENARIOS

SEATS={
 'dispatch':{'name':'组织与调度岗','duty':'coordinator'},
 'plan_review':{'name':'方案审核岗','duty':'reviewer'},
 'security':{'name':'保安执行岗','duty':'executor'},
 'cleaning':{'name':'保洁执行岗','duty':'executor'},
 'acceptance':{'name':'独立验收岗','duty':'reviewer'},
 'knowledge':{'name':'经验审核岗','duty':'knowledge'},
}
def session_for(db,activity_id):
 return db.query(TeachingSession).filter_by(activity_id=activity_id).first()

def scope_duties(db,user,activity_id,normal):
 session=session_for(db,activity_id)
 if not session:return set() if user.role in ('student','teacher') else normal
 if user.role=='admin':return normal
 if user.role=='teacher':return {'coordinator','reviewer','knowledge'} if session.teacher_id==user.id else set()
 if user.role!='student' or session.status=='draft':return set()
 seat=db.query(TeachingSeat).filter_by(session_id=session.id,user_id=user.id).first()
 return {SEATS[seat.seat]['duty']} if seat else set()

def writable(db,user,activity_id):
 session=session_for(db,activity_id)
 if session and db.info.get('request_method','GET') not in ('GET','HEAD','OPTIONS'):
  if session.status!='published':raise BusinessError('CLASS_READ_ONLY','课堂尚未发布、已暂停或已进入复盘，岗位成果只读',status_code=409)
  if user.role=='teacher':raise BusinessError('TEACHER_OBSERVER','教师通过教学控制台组织课堂，不代替学生完成岗位操作',status_code=403)

def seat_action(db,user,activity_id,allowed):
 session=session_for(db,activity_id)
 if not session or user.role=='admin':return
 seat=db.query(TeachingSeat).filter_by(session_id=session.id,user_id=user.id).first()
 if not seat or seat.seat not in allowed:raise BusinessError('TEACHING_SEAT_FORBIDDEN','此操作不属于当前教学岗位',status_code=403)

def visible_activities(db,user,activities):
 from app.core.auth import duties
 return [a for a in activities if duties(db,user,a.id)]

# Task briefs express learning obligations, not additional business privileges.
BRIEFS={
 'dispatch':dict(task='组织资料核实、编制预案并分派任务',questions='哪些是事实、哪些待核实？为什么优先处理这些风险？资源不足时如何协调？',deliverable='风险判断、预案版本、任务分工及交接要求',criteria='风险有依据，措施有触发条件，任务责任和升级路径清楚'),
 'plan_review':dict(task='独立核验资料与预案，提出审核意见',questions='小智是否把推测当成事实？措施是否对应风险？哪些缺口影响批准？',deliverable='核验记录、批准或退回意见及理由',criteria='逐项核查证据，指出关键缺口，不以模型结论代替审核'),
 'security':dict(task='模拟核查通道与秩序，执行分派的保障任务',questions='现场发现什么？证据是否充分？何时停止执行并升级报告？',deliverable='SOP记录、模拟照片、发现与行动依据、升级说明',criteria='证据对应任务，说明行动理由，及时交接和上报异常'),
 'cleaning':dict(task='模拟检查积水、地面与环境，完成清理保障',questions='处理范围是否清楚？是否存在超出岗位能力的风险？需要谁配合？',deliverable='SOP记录、模拟照片、处理范围与依据、协作说明',criteria='明确学生操作边界，反馈实际结果，不将清理等同于安全确认'),
 'acceptance':dict(task='独立核对执行结果和完成条件',questions='照片和SOP能否证明完成？哪些证据需要补充？是否具备验收条件？',deliverable='验收或退回意见、证据缺口和补做要求',criteria='依据完成标准独立判断，不以提交动作代替验收'),
 'knowledge':dict(task='审核小智自动提炼的候选经验',questions='经验是否有来源？适用条件和未知是否保留？是否过度泛化？',deliverable='经验修订、发布或退回理由及适用边界',criteria='可追溯、有边界，未经验证的经验不作为普遍结论'),
}

def scenario_snapshot(key):
 """Freeze the material and role briefs used by a new class, independent of future catalog edits."""
 sc=deepcopy(SCENARIOS[key])
 briefs=deepcopy(BRIEFS)
 briefs['dispatch']['questions']=sc['decision']
 briefs['dispatch']['deliverable']='、'.join(sc['deliverables'])+'，以及任务分工与交接依据'
 briefs['plan_review']['questions']=sc['review_focus']+'？哪些缺口影响本次审核？'
 briefs['acceptance']['questions']=sc['acceptance_focus']+'？需要补充什么依据？'
 briefs['knowledge']['questions']='候选是否只适用于'+sc['experience_scope']+'？来源与边界是否充分？'
 for seat,(task,questions,deliverable) in sc['execution'].items():
  briefs[seat].update(task=task,questions=questions,deliverable=deliverable)
 sc.update(base_materials=sc['materials'],briefs=briefs,catalog_version='2026-10-07-v1')
 return sc

def lesson_briefs(scenario):
 # Historical classes retain their original generic brief. Do not silently apply today's catalog.
 return deepcopy(scenario.get('briefs') or BRIEFS)

def require_initial(db,user,activity_id):
 from app.models.teaching import TeachingLearning
 s=session_for(db,activity_id)
 if s and user.role=='student' and s.scenario.get('teaching',{}).get('independent_first'):
  if not db.query(TeachingLearning).filter_by(session_id=s.id,user_id=user.id).first():
   raise BusinessError('INITIAL_JUDGMENT_REQUIRED','请先在岗位学习任务中提交独立判断，再使用小智辅助',status_code=409)
