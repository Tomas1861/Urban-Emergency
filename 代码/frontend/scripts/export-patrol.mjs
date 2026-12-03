// Export the same Vue map and all its local imagery as one offline HTML file.
import {writeFile} from 'node:fs/promises'
import {resolve, dirname} from 'node:path'
import {fileURLToPath} from 'node:url'
import {build} from 'vite'
import vue from '@vitejs/plugin-vue'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const output = process.argv[2]
if (!output) throw new Error('请指定输出 HTML 的完整路径')
const entry = resolve(root, 'scripts/patrol-preview-entry.js')
const result = await build({
  root, configFile:false, publicDir:false,
  define:{'process.env.NODE_ENV':JSON.stringify('production')},
  plugins:[vue(),{
    name:'patrol-preview',
    resolveId(id){if(id===entry)return entry},
    load(id){
      if(id===entry)return "import {createApp} from 'vue'; import PatrolMap from '/src/showcase/PatrolMap.vue'; createApp(PatrolMap).mount('#map')"
    },
  }],
  build:{write:false, lib:{entry,name:'PatrolPreview',formats:['iife']}},
})
const files = (Array.isArray(result)?result:[result]).flatMap(bundle=>bundle.output)
const script = files.find(file=>file.type==='chunk'&&file.isEntry).code.replaceAll('</script','<\\/script')
const css = files.filter(file=>file.fileName.endsWith('.css')).map(file=>file.source).join('\n')
await writeFile(output,`<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>复兴岛 · 智能小车巡航地图</title>
<style>*{box-sizing:border-box}body{margin:0;padding:clamp(8px,2vw,26px);background:#eef3f4;font-family:system-ui,"PingFang SC","Microsoft YaHei",sans-serif}main{max-width:1240px;margin:0 auto}${css}</style></head>
<body><main id="map"></main><script>${script}</script></body></html>`)
