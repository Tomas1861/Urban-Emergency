import { createRouter, createWebHistory } from "vue-router";
import {ElMessage} from "element-plus";

import {auth,loadIdentity,defaultSection} from "../workbench/auth.js";

const routes = [
  {path:"/connection-error",component:()=>import("../workbench/ConnectionErrorView.vue"),meta:{workspace:true,public:true}},
  {path:"/teaching",component:()=>import("../workbench/TeachingClassroomView.vue"),meta:{workspace:true}},
  {path:"/login",component:()=>import("../workbench/LoginView.vue"),meta:{workspace:true,public:true}},
  {path:"/workbench/:section?",component:()=>import("../workbench/WorkbenchView.vue"),meta:{workspace:true}},
  { path: "/", redirect: "/workbench" },
  { path: "/showcase/tour", redirect: to=>({path:"/showcase/overview",query:to.query}) },
  { path: "/showcase/risk-report", redirect: to=>({path:'/showcase/decision',query:{...to.query,phase:'preparation'}}) },
  { path: "/showcase/ontology-about", redirect: to=>({path:"/showcase/ontology",query:{...to.query,view:"about"}}) },
  { path: "/showcase/:section?", name: "showcase", component: () => import("../showcase/ShowcaseView.vue"), meta: { showcase: true } },
  { path: "/activities", name: "activities", redirect: "/showcase/activities" },
  { path: "/activities/:id", name: "activity-detail", redirect: to=>({path:"/showcase/activities",query:{activity:to.params.id}}) },
  ...[
    ['new','event-new'],[':id','event-editor'],[':id/knowledge','knowledge-selection'],
    [':id/plan','plan-editor'],[':id/tasks','task-board'],[':id/execution','execution-panel'],[':id/report','report-editor'],
  ].map(([suffix,name])=>({path:'/showcase/incidents/'+suffix,alias:'/events/'+suffix,name,
    component:()=>import('../showcase/ShowcaseView.vue'),meta:{showcase:true,incident:true}})),
  { path: "/knowledge", name: "knowledge-admin", component: () => import("../views/KnowledgeAdminView.vue") },
  { path: "/dashboard", name: "dashboard", component: () => import("../views/DashboardView.vue") },
];

const router=createRouter({
  history: createWebHistory(),
  routes,
});

router.beforeEach(async (to,from)=>{
  if(to.path==='/showcase/decision'&&to.query.phase==='perception'){const {phase,...query}=to.query;return {path:'/showcase/perception',query}}
  if(to.meta.public)return true;
  let user;
  try{user=await loadIdentity()}catch{ElMessage.error('服务暂不可用，登录状态未判定失效；请稍后重试');return from.matched.length?false:{path:'/connection-error',query:{returnTo:to.fullPath}}}
  if(!user)return '/login';
  if(to.path==='/teaching')return true;
  if(['student','teacher'].includes(user.role)&&to.path.startsWith('/workbench')&&!to.query.activity)return '/teaching';
  if(to.path==='/workbench')return {path:user.admin?'/showcase/overview':'/workbench/'+defaultSection(user),query:to.query};
  if(to.path.startsWith('/workbench/'))return true;
  if(user.admin)return true;
  if(to.meta.incident && !['teacher','student'].includes(user.role)){
    let activity=to.query.activityId||to.query.activity;
    if(to.name!=='event-new'){
      try{const {getEvent}=await import('../api/events.js');activity=(await getEvent(to.params.id)).activity_id}catch{return '/workbench/'+defaultSection(user)}
    }
    if(user.activities.some(a=>a.id===activity&&a.duties.some(d=>(to.name==='event-new'?['coordinator']:['coordinator','reviewer']).includes(d))))return true;
  }
  if(['/showcase/perception','/showcase/library'].includes(to.path)&&user.activities.some(a=>!to.query.activity||a.id===to.query.activity))return true;
  if(['/showcase/activities','/showcase/ontology','/showcase/ontology-about'].includes(to.path)&&user.activities.some(a=>(!to.query.activity||a.id===to.query.activity)&&a.duties.some(d=>['coordinator','reviewer'].includes(d))))return true;
  if(to.path==='/showcase/activities'&&user.role==='teacher')return true;
  if(to.path==='/showcase/decision'&&user.activities.some(a=>a.id===to.query.activity&&(a.duties.includes('coordinator')||(to.query.phase==='experience'&&a.duties.includes('reviewer')))))return true;
  return '/workbench/'+defaultSection(user);
});
export default router;
