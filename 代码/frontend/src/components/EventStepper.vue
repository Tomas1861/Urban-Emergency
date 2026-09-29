<script setup>
import { computed } from "vue";
import {incidentStages} from "../showcase/incidentWorkflow.js";
import { useRoute } from "vue-router";

const props = defineProps({ eventId: { type: String, required: true }, activityId: String });

const STEPS = incidentStages.map(s=>({key:s.name,label:s.label}));
const route = useRoute();
const activeKey = computed(() => route.name);
</script>

<template>
  <div class="stepper">
    <router-link
      v-for="s in STEPS"
      :key="s.key"
      :to="{ name: s.key, params: { id: eventId }, query: { activity: activityId || route.query.activity } }"
      class="step"
      :class="{ active: activeKey === s.key }"
    >
      {{ s.label }}
    </router-link>
  </div>
</template>

<style scoped>
.stepper {
  display: flex; gap: 6px; margin-bottom: 18px; flex-wrap: wrap;
}
.step {
  font-size: 12.5px; color: var(--muted); text-decoration: none;
  padding: 7px 14px; border: 1px solid var(--line); border-radius: 4px; background: var(--panel);
}
.step:hover { color: var(--ink); border-color: var(--dim); }
.step.active { color: #fff; border-color: #347f72; background: #347f72; }
</style>
