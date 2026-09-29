"""Standalone actual stdio protocol test, isolated SQLite + loopback backend.
Run: .venv-local/bin/python tests/mcp_protocol_check.py
"""
import asyncio,json,os,socket,subprocess,sys,tempfile,time
from pathlib import Path
import httpx
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
ROOT=Path(__file__).resolve().parents[1]
SEED='''
from datetime import datetime
from app.main import app
from app.core.database import Base,engine,SessionLocal
from app.core.auth import hash_password
from app.models.activity import Activity
from app.models.user import User
from app.models.workspace import ActivityMember,WorkItem,Experience
Base.metadata.create_all(engine)
with SessionLocal() as db:
 for id in ('A','B'):db.add(Activity(id=id,name='MCP隔离活动'+id,type='测试',location='测试场地',start_time=datetime.now(),end_time=datetime.now()))
 for id in ('admin','guard','other'):db.add(User(id=id,username=id,password_hash=hash_password('mcp-test-only'),role='admin' if id=='admin' else 'user'))
 db.flush();db.add(ActivityMember(activity_id='A',user_id='guard',duty='executor'))
 for id,owner in [('W1','guard'),('W2','other')]:db.add(WorkItem(id=id,activity_id='A',assignee_id=owner,created_by='admin',title=id,sop=['测试'],completion_criteria='测试',status='accepted'))
 db.flush()
 for id,status in [('E1','published'),('E2','candidate'),('E3','revoked')]:db.add(Experience(id=id,activity_id='A',work_id='W1',author_id='admin',title=id,content='测试经验',scope='仅测试',status=status))
 db.commit()
import uvicorn
uvicorn.run(app,host='127.0.0.1',port=int(__import__('os').environ['TEST_PORT']),log_level='error')
'''
async def scenario(api):
 params=StdioServerParameters(command=sys.executable,args=['-m','app.mcp.server'],cwd=str(ROOT),env={**os.environ,'FUXING_API_URL':api,'FUXING_MCP_USERNAME':'guard','FUXING_MCP_PASSWORD':'mcp-test-only'})
 async with stdio_client(params) as (read,write):
  async with ClientSession(read,write) as session:
   await session.initialize()
   tools=(await session.list_tools()).tools
   assert len(tools)==9 and all(t.annotations.readOnlyHint for t in tools)
   async def call(name,args={}):
    r=await session.call_tool(name,args)
    return r,r.structuredContent
   r,data=await call('list_activities');assert not r.isError and [x['id'] for x in data['items']]==['A']
   r,data=await call('list_task_results',{'activity_id':'A'});assert not r.isError and [x['id'] for x in data['items']]==['W1']
   r,data=await call('search_published_experiences',{'activity_id':'A'});assert [x['id'] for x in data['items']]==['E1']
   r,data=await call('get_activity_weather',{'activity_id':'A'});assert not r.isError and data['status']=='unconfigured'
   r,data=await call('search_reference_chunks',{'activity_id':'A','query':'排水'});assert not r.isError and data['items']==[]
   r,data=await call('search_external_documents',{'activity_id':'A'});assert not r.isError and data['items']==[]
   r,_=await call('list_task_results',{'activity_id':'B'});assert r.isError
   r,_=await call('get_activity_context',{'activity_id':'A'});assert r.isError
   r,_=await call('list_task_results',{'activity_id':'../B'});assert r.isError
   r,_=await call('list_activities',{'limit':101});assert r.isError
   r,_=await call('approve_plan',{});assert r.isError
   with httpx.Client(base_url=api) as admin:
    assert admin.post('/api/auth/login',json={'username':'admin','password':'mcp-test-only'}).status_code==200
    assert admin.post('/api/workbench/accounts/guard/disable').status_code==200
   r,_=await call('list_activities');assert r.isError
   print('PASS MCP initialize, tools/list, structured calls, activity/task isolation, published-only, invalid args, no write tools, disabled account revocation')

def main():
 with tempfile.TemporaryDirectory(prefix='fuxing-mcp-') as temp:
  with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
  env={**os.environ,'DATABASE_URL':'sqlite:///'+str(Path(temp)/'test.db'),'STORAGE_DIR':str(Path(temp)/'storage'),'TEST_PORT':str(port),'DEEPSEEK_API_KEY':'','KIMI_API_KEY':''}
  process=subprocess.Popen([sys.executable,'-c',SEED],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  api=f'http://127.0.0.1:{port}'
  try:
   for _ in range(100):
    if process.poll() is not None:raise RuntimeError('Isolated backend failed to start')
    try:
     if httpx.get(api+'/api/health').status_code==200:break
    except httpx.HTTPError:pass
    time.sleep(.1)
   else:raise RuntimeError('Isolated backend timed out')
   asyncio.run(scenario(api))
  finally:process.terminate();process.wait(timeout=10)
if __name__=='__main__':main()
