import { createApp } from "vue";
import { createPinia } from "pinia";
import ElementPlus from "element-plus";
import "element-plus/dist/index.css";
import "element-plus/theme-chalk/dark/css-vars.css";
import "./style.css";
import App from "./App.vue";
import router from "./router";

document.documentElement.classList.add("dark");
router.afterEach(to=>{
  document.documentElement.classList.toggle('incident-theme',!!to.meta.incident);
  document.documentElement.classList.toggle('dark',!to.meta.incident);
});

const app = createApp(App);
app.use(createPinia());
app.use(router);
app.use(ElementPlus);
app.mount("#app");
