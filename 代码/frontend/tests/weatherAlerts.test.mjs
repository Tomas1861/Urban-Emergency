import test from 'node:test'
import assert from 'node:assert/strict'
import {weatherAlerts} from '../src/showcase/weatherAlerts.js'
const now=Date.parse('2026-09-18T00:00:00Z')
const data=c=>({status:'fresh',snapshot:{expires_at:'2026-09-18T01:00:00Z',data:{current:c}}})
test('missing or expired weather never produces weather conclusions',()=>{assert.equal(weatherAlerts(null,now)[0].kind,'data');assert.equal(weatherAlerts(data({temperature_2m:40}),now+7200000)[0].kind,'data')})
test('internal thresholds yield only attention prompts and missing values remain unknown',()=>{assert.equal(weatherAlerts(data({precipitation:11,wind_gusts_10m:12,temperature_2m:36}),now).length,3);assert.ok(weatherAlerts(data({}),now).some(a=>a.title==='部分气象指标缺失'));assert.equal(weatherAlerts(data({precipitation:0,wind_gusts_10m:0,temperature_2m:25}),now)[0].kind,'info')})
