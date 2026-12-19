import { ref } from 'vue'

export const snapshotChanged = ref(false)

export async function readSnapshot<T>(path:string,id:string,signal:AbortSignal):Promise<T> {
  const url = new URL(path, location.origin)
  url.searchParams.set('snapshot_id', id)
  const response = await fetch(url, {signal})
  if (!response.ok && response.status !== 409) throw Error('读取失败')
  const result = response.ok ? await response.json() : null
  signal.throwIfAborted()
  if (!id || result?.snapshot_id !== id) {
    snapshotChanged.value = true
    throw Error('快照已变化')
  }
  return result
}
