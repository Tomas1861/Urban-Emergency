<script setup>
import {canReviewEvent} from "../showcase/incidentWorkflow.js";
import { useRouter } from "vue-router";
import { ref, onMounted } from "vue";
import { getEvent, generateReport } from "../api/events";
import { findPlanByEvent } from "../api/plans";
import { listPlanTasks } from "../api/tasks";
import { findReportByEvent, listReportVersions, saveManualReportVersion, exportReportUrl } from "../api/reports";
import { listRoles } from "../api/roles";
import { ElMessage } from "element-plus";
import StatusChip from "../components/StatusChip.vue";
import EventStepper from "../components/EventStepper.vue";
import GroundingPanel from "../components/GroundingPanel.vue";

const props = defineProps({ id: { type: String, required: true } });

const router = useRouter();
const event = ref(null);
const report = ref(null);
const versions = ref([]);
const currentContent = ref(null);
const tasks = ref([]);
const roles = ref([]);
const generating = ref(false);
const confirming = ref(false);

async function load() {
  event.value = await getEvent(props.id);
  const plan = await findPlanByEvent(props.id);
  if (plan) tasks.value = await listPlanTasks(plan.id);
  roles.value = await listRoles({event_id:props.id});
  report.value = await findReportByEvent(props.id);
  if (report.value) {
    versions.value = await listReportVersions(report.value.id);
    const current = versions.value.find((v) => v.id === report.value.current_version_id);
    currentContent.value = current?.structured_content || null;
  }
}

function roleName(id) {
  return roles.value.find((r) => r.id === id)?.role_name || id;
}

async function doGenerate() {
  generating.value = true;
  try {
    await generateReport(props.id, {});
    ElMessage.success("复盘报告已生成");
    await load();
  } catch (e) {
    if (e.code === "MODEL_CALL_FAILED") ElMessage.warning('本次模型生成失败，请检查服务后重试。');
  } finally {
    generating.value = false;
  }
}

async function doConfirm() {
  const event = await getEvent(props.id);
  router.push({path:'/workbench/reviews',query:{activity:event.activity_id}});
}


onMounted(load);
</script>

<template>
  <EventStepper :event-id="id" />
  <div class="page-header">
    <div>
      <h2>复盘报告</h2>
      <div class="sub">基于事件、预案、任务执行记录自动生成复盘报告与改进建议</div>
    </div>
    <StatusChip v-if="report" :status="report.status" />
  </div>
  <GroundingPanel v-if="currentContent" :event-id="id" kind="report_generation" :stamp="report?.current_version_id" />

  <div v-if="!currentContent" class="card">
    <div class="card-title">尚未生成复盘报告</div>
    <p v-if="!canReviewEvent(event?.status)" class="sub">事件结束后再编制复盘报告；处置期间请在“执行与验收”查看进度和反馈。</p>
    <div style="display:flex;gap:10px">
      <el-button type="primary" :loading="generating" :disabled="!canReviewEvent(event?.status)" @click="doGenerate">AI 生成复盘报告</el-button>
    </div>
  </div>

  <template v-else>
    <div class="grid-3">
      <div class="card">
        <div class="card-title">任务总数</div>
        <div style="font-size:24px;font-family:var(--mono)">{{ currentContent.task_statistics.total }}</div>
      </div>
      <div class="card">
        <div class="card-title">已完成</div>
        <div style="font-size:24px;font-family:var(--mono);color:var(--teal)">{{ currentContent.task_statistics.completed }}</div>
      </div>
      <div class="card">
        <div class="card-title">未完成 / 已取消</div>
        <div style="font-size:24px;font-family:var(--mono);color:var(--red)">
          {{ currentContent.task_statistics.incomplete }} / {{ currentContent.task_statistics.cancelled }}
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-title"><span>{{ currentContent.report_title }}</span>
        <div>
          <el-button size="small" type="primary" :loading="confirming" :disabled="report.status === 'confirmed'" @click="doConfirm">进入独立审核台</el-button>
          <span>经验由任务验收后自动提炼，在应急经验库审核发布。</span>
          <el-button size="small" tag="a" :href="exportReportUrl(report.id)" target="_blank">导出 Word</el-button>
        </div>
      </div>

      <h4>事件处置时间线</h4>
      <ul>
        <li v-for="(t, i) in currentContent.timeline" :key="i">{{ t.time }} · {{ t.description }}</li>
      </ul>

      <h4>岗位任务执行情况</h4>
      <el-table :data="currentContent.role_statistics" size="small">
        <el-table-column prop="role_name" label="岗位" width="100" />
        <el-table-column prop="total" label="任务数" width="80" />
        <el-table-column prop="completed" label="完成数" width="80" />
        <el-table-column label="完成率">
          <template #default="{ row }"><el-progress :percentage="Math.round(row.completion_rate*100)" :stroke-width="6" color="var(--teal)" /></template>
        </el-table-column>
      </el-table>

      <div class="grid-2" style="margin-top:12px">
        <div>
          <h4>有效做法</h4>
          <ul><li v-for="(p,i) in currentContent.effective_practices" :key="i">{{ p }}</li></ul>
          <h4>存在问题</h4>
          <ul><li v-for="(p,i) in currentContent.problems" :key="i">{{ p }}</li></ul>
        </div>
        <div>
          <h4>改进建议</h4>
          <p class="sub" v-if="currentContent.recommendations.plan.length">预案：{{ currentContent.recommendations.plan.join('；') }}</p>
          <p class="sub" v-if="currentContent.recommendations.knowledge_base.length">知识库：{{ currentContent.recommendations.knowledge_base.join('；') }}</p>
          <p class="sub" v-if="currentContent.recommendations.teaching.length">教学：{{ currentContent.recommendations.teaching.join('；') }}</p>

          <h4>案例沉淀摘要</h4>
          <div style="display:flex;flex-wrap:wrap;gap:6px">
            <el-tag v-for="tg in currentContent.case_summary.tags" :key="tg" size="small">{{ tg }}</el-tag>
          </div>
        </div>
      </div>
    </div>
  </template>
</template>
