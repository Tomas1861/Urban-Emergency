<script setup>
import { computed, ref } from "vue";
import { useRoute, useRouter } from "vue-router";

const route = useRoute();
const router = useRouter();
const crumb = computed(() => route.meta?.title || "");
// 路由还没解析完时 route.meta 是空的，会先闪出下面这套旧布局；等路由就绪再决定用哪套布局。
const ready = ref(false);
router.isReady().then(() => { ready.value = true; });
</script>

<template>
  <div v-if="!ready" class="boot" aria-hidden="true"></div>
  <router-view v-else-if="route.meta.showcase || route.meta.workspace" />
  <div v-else class="app-shell">
    <aside class="app-sidebar">
      <div class="brand">
        <div class="t1">复兴小智</div>
        <div class="t2">应急预案<b>智能生成</b>平台</div>
      </div>
      <nav class="app-nav">
        <div class="grp">总览</div>
        <router-link to="/workbench">我的岗位工作台</router-link>
        <router-link :to="{ name: 'dashboard' }">态势大屏</router-link>
        <router-link :to="{ name: 'activities' }">活动列表</router-link>
        <router-link to="/showcase/decision?phase=preparation">应急决策中心</router-link>

        <div class="grp">知识管理</div>
        <router-link :to="{ name: 'knowledge-admin' }">知识库后台</router-link>
      </nav>
      <div style="padding:14px 18px;border-top:1px solid var(--line);font-size:11px;color:var(--dim)">
        MVP 教学实践演示
      </div>
    </aside>

    <div class="app-main">
      <div class="app-topbar">
        <span class="crumb">量子城市 · 复兴岛应急管理协同平台</span>
      </div>
      <div class="app-content">
        <router-view />
      </div>
    </div>
  </div>
</template>

<style>
.boot{position:fixed;inset:0;background:#f5f7f9}
</style>
