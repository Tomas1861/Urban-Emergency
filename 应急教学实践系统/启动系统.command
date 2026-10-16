#!/bin/zsh
set -eu
cd "${0:A:h}"
if [[ -x .venv/bin/python ]]; then
  interpreter=.venv/bin/python
elif [[ -x ../代码/backend/.venv-local/bin/python ]]; then
  interpreter=../代码/backend/.venv-local/bin/python
else
  interpreter=${TEACHING_PYTHON:-python3}
fi
print '应急案例教研：http://127.0.0.1:5186'
print '本地演示账号 teacher / reviewer / student1…student6 / admin；密码 Demo123!'
exec "$interpreter" -m uvicorn app.main:production_app --factory --host 127.0.0.1 --port 5186
