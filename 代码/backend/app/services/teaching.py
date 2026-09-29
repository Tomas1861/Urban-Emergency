from app.models.teaching import TeachingSession,TeachingSeat
from app.core.exceptions import BusinessError

SEATS={
 'dispatch':{'name':'组织与调度岗','duty':'coordinator'},
 'plan_review':{'name':'方案审核岗','duty':'reviewer'},
 'security':{'name':'保安执行岗','duty':'executor'},
 'cleaning':{'name':'保洁执行岗','duty':'executor'},
 'acceptance':{'name':'独立验收岗','duty':'reviewer'},
 'knowledge':{'name':'经验审核岗','duty':'knowledge'},
}
SCENARIOS={
 'rain':{'title':'强降雨与通道积水','brief':'【教学模拟】复兴岛户外活动筹备期间接到强降雨情境提示。东侧通道可能积水，需核对排水、通行条件和岗位安排。材料不含实际天气预警，是否积水及影响范围须模拟现场补证。',
 'objectives':['区分已知事实与待核实问题','核查小智的条件性建议','组织通道巡查与地面清理任务','用证据完成验收和经验审核'],
 'materials':'【合成教学材料】预计观众200人；模拟场地东侧入口、西侧出口分设，容量和排水能力待核实；不设置真实到岗或验收结论。'},
 'power':{'title':'停电与通信中断','brief':'【教学模拟】复兴岛活动筹备中，需要为临时供电异常和通信中断制定措施。是否存在故障、备用照明状态均待核实。学生只开展模拟核查，不操作真实电气设备。',
 'objectives':['识别用电资料缺口','明确专业岗位与学生操作边界','组织通道和现场环境检查','提出暂停与恢复建议并交有权人员判断'],
 'materials':'【合成教学材料】预计观众200人；模拟舞台与观众区域分设，电工核查和备用电源记录尚未提供。'},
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
  if session.status!='published':raise BusinessError('CLASS_READ_ONLY','课堂尚未发布或已进入复盘，岗位成果只读',status_code=409)
  if user.role=='teacher':raise BusinessError('TEACHER_OBSERVER','教师通过教学控制台组织课堂，不代替学生完成岗位操作',status_code=403)

def seat_action(db,user,activity_id,allowed):
 session=session_for(db,activity_id)
 if not session or user.role=='admin':return
 seat=db.query(TeachingSeat).filter_by(session_id=session.id,user_id=user.id).first()
 if not seat or seat.seat not in allowed:raise BusinessError('TEACHING_SEAT_FORBIDDEN','此操作不属于当前教学岗位',status_code=403)

def visible_activities(db,user,activities):
 from app.core.auth import duties
 return [a for a in activities if duties(db,user,a.id)]
