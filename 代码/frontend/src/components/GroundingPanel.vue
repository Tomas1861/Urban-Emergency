<script setup>
import { ref, watch, computed } from "vue";
import { getEventGrounding } from "../api/events";

// 展示某个 Agent 最近一次生成时"输出与依据对应校验"的结果。
// 这些是词面和数值层面的核对：找不到依据不等于一定错，找到依据也不等于一定对，作用是把需要人看一眼的位置标出来。
const props = defineProps({
  eventId: { type: String, required: true },
  kind: { type: String, required: true }, // event_analysis | plan_generation | task_generation | report_generation
  stamp: { type: [String, Number], default: "" }, // 变化时重新读取（例如重新生成之后）
});

const run = ref(null);
const loading = ref(false);
const failed = ref(false);

let sequence = 0;
async function load() {
  const request = ++sequence;
  run.value = null;
  loading.value = true;
  failed.value = false;
  try {
    const all = await getEventGrounding(props.eventId);
    if (request === sequence) run.value = all?.[props.kind] || null;
  } catch {
    if (request === sequence) failed.value = true;
  } finally {
    if (request === sequence) loading.value = false;
  }
}
watch(() => [props.eventId, props.kind, props.stamp], load, { immediate: true });

const findings = computed(() => run.value?.findings || []);
const attention = computed(() => findings.value.filter((f) => f.severity !== "info"));
const hints = computed(() => findings.value.filter((f) => f.severity === "info"));
const ACTION = { repaired: "已按依据纠正", dropped: "已移除", flag: "" };
</script>

<template>
  <p v-if="failed" class="grounding">依据核查暂时无法读取，请重试；当前核查状态未知。</p>
  <details v-else-if="run" class="grounding" :open="attention.length > 0">
    <summary>
      <b>输出与依据对应校验</b>
      <span v-if="run.state !== 'checked'" class="tag warn">当前版本待核查</span>
      <span v-else-if="attention.length" class="tag warn">{{ attention.length }} 项需要核对</span>
      <span v-else class="tag ok">未发现需要核对的项</span>
      <span v-if="hints.length" class="tag">{{ hints.length }} 条提示</span>
    </summary>
    <p v-if="run.state !== 'checked'" class="note">{{ run.message }}</p>
    <ul v-if="attention.length">
      <li v-for="(f, i) in attention" :key="'a' + i">
        <span v-if="ACTION[f.action]" class="act">{{ ACTION[f.action] }}</span>
        <b>{{ f.claim }}</b>
        <span class="why">{{ f.reason }}</span>
      </li>
    </ul>
    <details v-if="hints.length" class="more">
      <summary>另有 {{ hints.length }} 条提示（模型推断、未在依据里出现的内容）</summary>
      <ul>
        <li v-for="(f, i) in hints" :key="'h' + i"><b>{{ f.claim }}</b><span class="why">{{ f.reason }}</span></li>
      </ul>
    </details>
    <p class="note">只做词面和数值层面的核对，不判断事实真伪；找不到依据的位置请人工确认。</p>
  </details>
</template>

<style scoped>
.grounding { margin: 12px 0 16px; padding: 10px 14px; border: 1px solid rgba(128,128,128,.28); border-radius: 10px; font-size: 12px; line-height: 1.8; }
.grounding > summary { cursor: pointer; display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.tag { padding: 1px 8px; border-radius: 10px; background: rgba(128,128,128,.14); font-size: 11px; }
.tag.warn { background: rgba(214,140,30,.18); color: #b26b00; }
.tag.ok { background: rgba(40,150,100,.15); color: #2a8a5e; }
ul { margin: 8px 0 4px; padding-left: 18px; }
li { margin: 3px 0; }
.act { display: inline-block; margin-right: 6px; padding: 0 6px; border-radius: 4px; background: rgba(40,150,100,.15); color: #2a8a5e; font-size: 11px; }
.why { margin-left: 8px; opacity: .78; }
.more { margin-top: 6px; }
.more > summary { cursor: pointer; opacity: .8; }
.note { margin: 8px 0 0; opacity: .6; font-size: 11px; }
</style>
