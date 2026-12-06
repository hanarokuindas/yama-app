/* 画像の読み直し。回線が不安定なときに、1回失敗しただけで絵が欠けないようにする */
export const RETRIES = 3

// 読み直しのときはURLを少し変えて、失敗した結果をブラウザが使い回さないようにする
export const retryUrl = (url, tries) => (tries ? `${url}${url.includes('?') ? '&' : '?'}r=${tries}` : url)

/* 画像を先に読み込んでおく（失敗したら読み直す）。全部終わるか timeoutMs で終わる */
export function preloadImages(urls, timeoutMs = 8000) {
  const one = (url) => new Promise((resolve) => {
    let tries = 0
    const load = () => {
      const img = new Image()
      img.onload = () => resolve(true)
      img.onerror = () => {
        tries += 1
        if (tries > RETRIES) resolve(false)
        else setTimeout(load, 400 * tries)
      }
      img.src = retryUrl(url, tries)
    }
    load()
  })
  return Promise.race([
    Promise.all([...new Set(urls)].map(one)),
    new Promise((resolve) => setTimeout(resolve, timeoutMs)),
  ])
}
