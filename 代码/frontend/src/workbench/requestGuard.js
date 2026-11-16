// Each consumer owns a guard. Context changes and teardown invalidate even A→B→A requests.
export function createRequestGuard(context) {
  let serial = 0, alive = true
  return {
    begin() {
      const n = ++serial, key = context()
      return () => alive && serial === n && context() === key
    },
    invalidate() { serial++ },
    dispose() { alive = false; serial++ },
  }
}

export async function classroomExport(snapshot, fetchLearning, isCurrent) {
  const frozen = JSON.parse(JSON.stringify(snapshot))
  const learning = await fetchLearning(frozen.id)
  return isCurrent() ? {...frozen, learning} : null
}
