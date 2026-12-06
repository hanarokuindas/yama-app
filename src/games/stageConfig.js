/* ステージ定義（山探索）。クライアント要望（2026-12）：最初は重なりなしで、数とスピードで遊ぶ。
   重なり（下の標本が取れない）・お題・おじゃまは Lv5 から、ハズレは Lv7 から。

   Lv1〜4 … 重なりなし・お題なし。同じ標本を3つずつそろえて盤面を全部消せばクリア。
            レベルごとに標本の種類（＝数）が増え、制限時間が短くなる
   Lv5〜  … 重なりあり。上に出る「お題」を全部そろえるとクリア

   overlap     : 標本どうしが重なり、上に乗られた標本は取れない
   targetKinds : お題の種類数（0 ならお題なし）
   freeKinds   : お題なしのときの標本の種類数（3個ずつ）
   targetSets  : お題1種あたり何セット（＝3個）そろえるとクリアか
   decoyKinds  : おじゃまの種類数。3個ずつあり、そろえれば消せるがアルバムの対象にならない
   hazure      : ハズレの種類数。1〜2個しかなく、取るとフィルムの枠をふさぐ
   time        : 制限時間（秒） */
export const OVERLAP_FROM = 5
const HAZURE_FROM = 7

export function buildStage(level) {
  if (level < OVERLAP_FROM) {
    return {
      overlap: false, targetKinds: 0, freeKinds: 5 + level, targetSets: 1, decoyKinds: 0, hazure: 0,
      time: 100 - (level - 1) * 8, // 100・92・84・76秒
    }
  }
  const n = level - OVERLAP_FROM // 重なりが出てからの段数
  return {
    overlap: true,
    targetKinds: Math.min(3 + Math.floor(n / 2), 6),
    freeKinds: 0,
    targetSets: 1,
    decoyKinds: Math.min(9 + Math.floor(n / 2), 13),
    hazure: level >= HAZURE_FROM ? Math.min(1 + Math.floor((level - HAZURE_FROM) / 3), 3) : 0,
    time: Math.max(60, 100 - n * 4),
  }
}

// 登山のステージの★を山探索のレベルに置き換える（★★★だけ重なりあり）
export const CLIMB_LEVEL = { 1: 1, 2: 3, 3: OVERLAP_FROM }
