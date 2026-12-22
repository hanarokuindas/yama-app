"""単色の背景（白・緑・マゼンタ）で生成した標本イラストを切り抜いて、アプリ用の透過WebPにする。

  python tools/cutout_solid_bg.py <入力フォルダ> <出力フォルダ> [--preview 一覧.png] [--size 256] [--keep-holes] [--pale] [--despill]

入力フォルダの <ID>.png（A1.png・YAT13.png など）を読み、出力フォルダに <ID>.webp を書き出す。
同じ名前の古い .webp は上書きする。アプリの標本の絵は src/assets/specimens/<ID>.webp。

しくみ
  1. 画像の外周の色の中央値を背景色とみなす（白・緑・マゼンタのどれでもよい。1枚ごとに判定）
  2. 背景色に近い色のうち、外周とつながっている部分を背景にする。輪郭は色の近さで半透明にぼかす
  3. 葉や枝のすき間など、外周とつながらずに閉じ込められた背景色も透明にする（--keep-holes で無効）
     白い花びらが背景と同じ純白だと穴になるので、白い被写体は緑の背景で、
     白い花と緑の葉の両方があるものはマゼンタの背景で生成する
     緑・マゼンタの背景では、すき間の判定を少しゆるめる（被写体にまず無い色のため）
  4. 輪郭に残る背景色のにじみ（白い縁・緑のかぶり）を取り除く。輪郭の画素は、すぐ内側の被写体の色と
     背景色の混ざり具合から透明度を求め直す。緑・マゼンタの背景では、輪郭の近くの色かぶりも抑える
     背景に近い淡い色の面が輪郭にあるもの（透明な宝石など）が透けるときは --pale をつける
     （背景とみなす色の範囲をせまくする）
     緑・マゼンタの背景で、葉の細かいすき間や半透明の羽に背景の色がうつったときは --despill をつける
     （絵の全体から背景の色を取り除く。被写体に背景と似た色があるものには使わない）
  5. 被写体の範囲で切り出し、正方形の中央に余白をとって置き、指定の大きさに縮める

最後に、1枚ずつ注意点を表示する
  はみ出し … 被写体が画像の端に触れている（切れている可能性。作り直す）
  背景ムラ … 外周の色がそろっていない（模様・グラデーション・床がある可能性。作り直す）
  小さすぎ … 被写体が画像のごく一部しかない（切り抜きすぎの可能性。一覧で確かめる）
--preview を付けると、明るい背景と暗い背景に並べた確認用の一覧画像を書き出す。
"""
import argparse
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw

T_LO = 18    # 背景色からこれより近い色は完全に背景
T_HI = 70    # これより遠い色は完全に被写体。その間は半透明（輪郭のなめらかさ）
PALE = (8, 24)  # --pale のときの T_LO と T_HI
HOLE_T = 12  # 閉じ込められた背景（すき間）とみなす近さ
HOLE_T_KEY = 60  # 背景が緑・マゼンタのときの、すき間とみなす近さ
HOLE_MIN = 40  # すき間とみなす最小の面積（ピクセル）。小さい白い点は被写体の模様として残す
FILL = 0.88  # 出力の正方形のうち、被写体が占める大きさ
RIM = 3      # 輪郭とみなす幅（ピクセル）。背景の色が混ざっている範囲


def grow(mask, n):
    """mask を上下左右に n ピクセル広げる"""
    for _ in range(n):
        m = mask.copy()
        m[1:] |= mask[:-1]
        m[:-1] |= mask[1:]
        m[:, 1:] |= mask[:, :-1]
        m[:, :-1] |= mask[:, 1:]
        mask = m
    return mask


def spread_color(rgb, known, n):
    """known の画素の色を、まわりへ n ピクセル広げる。(色, 色が決まった画素) を返す"""
    color = np.where(known[..., None], rgb, 0).astype(np.float32)
    known = known.copy()
    for _ in range(n):
        c = np.pad(color, ((1, 1), (1, 1), (0, 0)))
        k = np.pad(known, 1).astype(np.float32)
        total = np.zeros_like(color)
        count = np.zeros(known.shape, dtype=np.float32)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            ys = slice(1 + dy, c.shape[0] - 1 + dy)
            xs = slice(1 + dx, c.shape[1] - 1 + dx)
            total += c[ys, xs]
            count += k[ys, xs]
        new = ~known & (count > 0)
        color[new] = total[new] / count[new][:, None]
        known |= new
    return color, known


def edge_connected(mask):
    """mask（True/False）のうち、画像の外周とつながっている部分"""
    h, w = mask.shape
    pad = np.zeros((h + 2, w + 2), dtype=np.uint8)
    pad[1:-1, 1:-1] = np.where(mask, 255, 0)
    pad[0, :] = pad[-1, :] = pad[:, 0] = pad[:, -1] = 255
    im = Image.fromarray(pad, 'L').copy()
    ImageDraw.floodfill(im, (0, 0), 128)
    return (np.asarray(im) == 128)[1:-1, 1:-1]


def large_regions(mask, min_area):
    """mask の連結成分（4近傍）のうち、面積が min_area 以上のものだけを True にした配列"""
    from collections import deque
    h, w = mask.shape
    seen = np.zeros_like(mask)
    keep = np.zeros_like(mask)
    for y0, x0 in zip(*np.nonzero(mask)):
        if seen[y0, x0]:
            continue
        seen[y0, x0] = True
        q, region = deque([(y0, x0)]), []
        while q:
            y, x = q.popleft()
            region.append((y, x))
            for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    q.append((ny, nx))
        if len(region) >= min_area:
            ys, xs = zip(*region)
            keep[list(ys), list(xs)] = True
    return keep


def cutout(path, size, keep_holes, pale=False, despill=False):
    t_lo, t_hi = PALE if pale else (T_LO, T_HI)
    rgb = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    h, w, _ = rgb.shape
    border = np.concatenate([rgb[:4].reshape(-1, 3), rgb[-4:].reshape(-1, 3),
                             rgb[:, :4].reshape(-1, 3), rgb[:, -4:].reshape(-1, 3)])
    bg = np.median(border, axis=0)
    notes = []
    if np.percentile(np.linalg.norm(border - bg, axis=1), 95) > T_LO:
        notes.append('背景ムラ')

    dist = np.linalg.norm(rgb - bg, axis=2)
    background = edge_connected(dist < t_hi)
    alpha = np.ones((h, w), dtype=np.float32)
    alpha[background] = np.clip((dist[background] - t_lo) / (t_hi - t_lo), 0, 1)

    is_green = bg[1] > bg[0] + 60 and bg[1] > bg[2] + 60
    is_magenta = min(bg[0], bg[2]) > bg[1] + 60
    if not keep_holes:
        inner = (dist < (HOLE_T_KEY if is_green or is_magenta else HOLE_T)) & ~background
        if inner.any():
            holes = large_regions(inner, HOLE_MIN)
            # すき間のふちの、背景色が混ざった画素も背景側に含める
            holes |= grow(holes, RIM) & (dist < t_hi)
            background |= holes
            alpha[holes] = np.clip((dist[holes] - t_lo) / (t_hi - t_lo), 0, 1)

    # 輪郭のにじみを取る：見えている色 = 被写体の色 × a + 背景色 × (1 - a) と考える
    # 輪郭のすぐ内側の色を「被写体の色」とみなして a を求め直す（黒い被写体に灰色の線が残るのを防ぐ）
    band = grow(background, RIM)
    fg, known = spread_color(rgb, ~band, RIM * 2 + 2)
    axis = fg - bg
    power = (axis ** 2).sum(axis=2)
    rim = band & known & (power > 100 ** 2) & (dist > t_lo)
    alpha[rim] = np.clip(((rgb - bg) * axis).sum(axis=2)[rim] / power[rim], 0, 1)

    # 細かいすき間に残った背景色：背景の色みの強さのぶんだけ透明にする
    if despill and (is_green or is_magenta):
        def key(c):
            if is_green:
                return c[..., 1] - np.maximum(c[..., 0], c[..., 2])
            return np.minimum(c[..., 0], c[..., 2]) - c[..., 1]
        k = np.clip(key(rgb) / key(bg), 0, 1)
        strong = k > 0.2
        alpha[strong] = np.minimum(alpha, 1 - k)[strong]

    a = alpha[..., None]
    soft = (alpha > 0) & (alpha < 1)
    fixed = np.where(a > 0.05, (rgb - bg * (1 - a)) / np.maximum(a, 0.05), 0)
    out = rgb.copy()
    out[soft] = np.clip(fixed[soft], 0, 255)
    # 緑・マゼンタの背景のときは、輪郭のまわり（背景から4px以内）に残った色かぶりを抑える
    if is_green or is_magenta:
        near = np.ones((h, w), dtype=bool) if despill else grow(alpha < 1, 4)
        if is_green:
            limit = np.maximum(out[..., 0], out[..., 2])
            spill = near & (out[..., 1] > limit)
            out[..., 1][spill] = limit[spill]
        else:
            over = np.minimum(out[..., 0], out[..., 2]) - out[..., 1]
            spill = near & (over > 0)
            out[..., 0][spill] -= over[spill]
            out[..., 2][spill] -= over[spill]
    out[alpha == 0] = 0

    ys, xs = np.nonzero(alpha > 0.1)
    if len(ys) == 0:
        return None, ['被写体なし']
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    if y0 <= 2 or x0 <= 2 or y1 >= h - 2 or x1 >= w - 2:
        notes.append('はみ出し')
    if (y1 - y0) * (x1 - x0) < 0.05 * h * w:
        notes.append('小さすぎ')

    rgba = np.dstack([out, alpha * 255]).astype(np.uint8)[y0:y1, x0:x1]
    side = int(max(y1 - y0, x1 - x0) / FILL)
    canvas = Image.new('RGBA', (side, side), (0, 0, 0, 0))
    canvas.paste(Image.fromarray(rgba, 'RGBA'), ((side - (x1 - x0)) // 2, (side - (y1 - y0)) // 2))
    return canvas.resize((size, size), Image.LANCZOS), notes


def preview(items, out):
    S, cols = 128, 10
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * S, rows * (S * 2 + 14)), (255, 255, 255))
    dr = ImageDraw.Draw(sheet)
    for i, (name, im) in enumerate(items):
        x, y = (i % cols) * S, (i // cols) * (S * 2 + 14)
        small = im.resize((S, S))
        for k, color in enumerate([(239, 228, 207), (40, 40, 48)]):  # アプリのベージュ・暗い色（白い縁が見える）
            tile = Image.new('RGB', (S, S), color)
            tile.paste(small, (0, 0), small)
            sheet.paste(tile, (x, y + k * S))
        dr.text((x + 2, y + 2 * S), name, fill=(0, 0, 0))
    sheet.save(out)


def main():
    ap = argparse.ArgumentParser(description='単色の背景の標本イラストを切り抜いて透過WebPにする')
    ap.add_argument('src')
    ap.add_argument('dst')
    ap.add_argument('--preview')
    ap.add_argument('--size', type=int, default=256)
    ap.add_argument('--keep-holes', action='store_true')
    ap.add_argument('--pale', action='store_true')
    ap.add_argument('--despill', action='store_true')
    args = ap.parse_args()

    names = sorted(f for f in os.listdir(args.src) if re.fullmatch(r'[A-Z]+\d+\.png', f))
    if not names:
        sys.exit(f'{args.src} に <ID>.png（例：A1.png）がありません')
    os.makedirs(args.dst, exist_ok=True)
    done, warned = [], 0
    for f in names:
        sid = f[:-4]
        im, notes = cutout(os.path.join(args.src, f), args.size, args.keep_holes, args.pale, args.despill)
        if im is None:
            print(f'{sid}: 失敗（{"・".join(notes)}）')
            warned += 1
            continue
        im.save(os.path.join(args.dst, f'{sid}.webp'), 'WEBP', quality=90, method=6)
        done.append((sid, im))
        if notes:
            warned += 1
        print(f'{sid}: OK' + (f'（注意：{"・".join(notes)}）' if notes else ''))
    if args.preview and done:
        preview(done, args.preview)
        print(f'確認用の一覧：{args.preview}')
    print(f'{len(done)}枚を書き出し、うち注意あり・失敗 {warned}枚')


if __name__ == '__main__':
    main()
