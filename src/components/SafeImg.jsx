import { useState } from 'react'
import { RETRIES, retryUrl } from '../utils/preload'

/* 読み込みに失敗したら少し待って読み直す画像。それでもだめなら fallback を出す。
   回線が不安定なとき（LINEのアプリ内ブラウザなど）に、壊れた画像のマークが出ないようにする */
export default function SafeImg({ src, fallback = null, ...props }) {
  const [state, setState] = useState({ base: src, tries: 0, waiting: false })
  if (state.base !== src) setState({ base: src, tries: 0, waiting: false }) // 別の画像になったら数え直す
  if (state.tries > RETRIES) return fallback
  const onError = () => {
    if (state.waiting) return
    const tries = state.tries + 1
    if (tries > RETRIES) { setState({ ...state, tries }); return }
    setState({ ...state, waiting: true })
    setTimeout(() => setState((s) => (s.base === src ? { base: src, tries, waiting: false } : s)), 400 * tries)
  }
  return <img {...props} src={retryUrl(src, state.tries)} onError={onError} />
}
