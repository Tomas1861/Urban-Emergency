"""30 人课堂并发压测：五间课堂 × 六岗学生，同时提交初稿、同时请求小智建议（真实模型）、同时提交修订。

只能对预演实例运行（例如服务器上的生产库副本），不要指向正式站点。
用法：
  python scripts/classroom_load_test.py <前端或后端地址> <教师账号> <密码文件> [课堂数=5]
请求带 Origin 头，地址需在预演实例的 CLASSROOM_ORIGINS 中。
"""
import asyncio, json, statistics, sys, time
import httpx

SEATS = ['dispatch', 'plan_review', 'security', 'cleaning', 'acceptance', 'knowledge']


def pct(values, p):
    values = sorted(values)
    return values[min(len(values) - 1, int(round(p / 100 * (len(values) - 1))))]


async def main():
    base, teacher, pw_file = sys.argv[1].rstrip('/'), sys.argv[2], sys.argv[3]
    rooms = int(sys.argv[4]) if len(sys.argv) > 4 else 5
    password = open(pw_file).read().strip()
    tag = time.strftime('%m%d%H%M%S')
    headers = {'Origin': base}
    limits = httpx.Limits(max_connections=200)

    async def client():
        return httpx.AsyncClient(base_url=base, headers=headers, timeout=300, limits=limits)

    async def call(c, method, url, **kw):
        r = await c.request(method, url, **kw)
        body = r.json()
        if not body.get('success'):
            raise RuntimeError(f'{method} {url} -> {r.status_code} {body.get("code")} {body.get("message")}')
        return body['data']

    t = await client()
    await call(t, 'POST', '/api/auth/login', json={'username': teacher, 'password': password})
    classes = []
    for i in range(rooms):
        s = await call(t, 'POST', '/api/teaching', json={'title': f'压测课堂 {tag}-{i+1}', 'scenario': 'rain'})
        for seat in SEATS:
            d = await call(t, 'GET', f'/api/teaching/{s["id"]}')
            await call(t, 'POST', f'/api/teaching/{s["id"]}/students', json={
                'username': f'lt_{tag}_{i+1}_{seat}', 'password': password, 'seat': seat,
                'student_name': f'压测{i+1}-{seat}', 'revision': d['revision']})
        d = await call(t, 'GET', f'/api/teaching/{s["id"]}')
        await call(t, 'POST', f'/api/teaching/{s["id"]}/control', json={'action': 'publish', 'revision': d['revision']})
        classes.append(s['id'])

    students = [(cid, i, seat) for i, cid in enumerate(classes) for seat in SEATS]
    clients = {}

    async def login(cid, i, seat):
        c = await client()
        await call(c, 'POST', '/api/auth/login', json={'username': f'lt_{tag}_{i+1}_{seat}', 'password': password})
        clients[(cid, seat)] = c

    result = {'base': base, 'rooms': rooms, 'students': len(students), 'stages': {}}

    async def stage(name, fn):
        times, errors = [], []

        async def one(st):
            a = time.perf_counter()
            try:
                extra = await fn(*st)
                times.append(time.perf_counter() - a)
                return extra
            except Exception as e:  # noqa: BLE001 — record every failure, keep the others running
                errors.append(str(e)[:200])
        a = time.perf_counter()
        extras = await asyncio.gather(*(one(st) for st in students))
        wall = time.perf_counter() - a
        result['stages'][name] = {
            'ok': len(times), 'failed': len(errors), 'wall_s': round(wall, 2),
            'p50_s': round(statistics.median(times), 2) if times else None,
            'p90_s': round(pct(times, 90), 2) if times else None,
            'max_s': round(max(times), 2) if times else None,
            'errors': sorted(set(errors))[:5]}
        return extras

    await stage('30人同时登录', login)

    async def initial(cid, i, seat):
        await call(clients[(cid, seat)], 'POST', f'/api/teaching/{cid}/learning/initial',
                   json={'content': f'{seat}：排水与通行条件尚未核实，先区分事实与未知，再确定本岗位行动和升级条件。'})
    await stage('30人同时提交初稿', initial)

    async def advice(cid, i, seat):
        c = clients[(cid, seat)]
        rec = (await call(c, 'GET', f'/api/teaching/{cid}/learning'))[0]
        r = await call(c, 'POST', f'/api/teaching/{cid}/learning/advice', json={'revision': rec['revision']})
        return bool(r.get('advice', {}).get('content'))
    flags = await stage('30人同时请求小智建议', advice)
    result['stages']['30人同时请求小智建议']['with_content'] = sum(1 for f in flags if f)

    async def final(cid, i, seat):
        c = clients[(cid, seat)]
        rec = (await call(c, 'GET', f'/api/teaching/{cid}/learning'))[0]
        await call(c, 'PUT', f'/api/teaching/{cid}/learning/final', json={
            'revision': rec['revision'], 'content': '东侧通道改为待核实，安排替代路线并明确交接。',
            'reason': '采纳补证建议；现场条件尚未核实，不直接下安全结论。'})
    await stage('30人同时提交修订', final)

    async def poll(cid, i, seat):
        c = clients[(cid, seat)]
        await call(c, 'GET', f'/api/teaching/{cid}')
        await call(c, 'GET', f'/api/teaching/{cid}/learning')
    await stage('30人同时刷新（一次轮询）', poll)

    for c in [t, *clients.values()]:
        await c.aclose()
    result['classes'] = classes
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    asyncio.run(main())
