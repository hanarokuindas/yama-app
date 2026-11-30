"""仮の文章一覧（社内用）から、クライアントにお送りする版を作る。
使い方: python3 tools/make_client_list.py docs/仮の文一覧_2026-11.xlsx docs/client/仮の文章一覧_2026-11.xlsx"""
import sys
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side

SRC, OUT = sys.argv[1], sys.argv[2]
src = load_workbook(SRC)

SCENES = {
    'welcome': 'ホーム画面の紹介', 'stats': 'ポイントと総合体力の説明', 'climbLocked': '登山の解放条件の説明',
    'goExplore': '山探索への誘導', 'pickArea': '山探索のエリア選択', 'explored': '山探索の終了後',
    'goTraining': 'トレーニングへの誘導', 'pickTraining': 'トレーニングの種目選択', 'trained': 'トレーニングの終了後',
    'finish': '案内の締めくくり', 'goClimb': '登山の解放時', 'gear': '装備の準備', 'onsen': '温泉の説明',
}
ORIGIN = {
    '自作（仮）': '仮の文章',
    '一部ラフ・一部自作': '一部ラフの文章を使用',
    'テスト用（リリース時に消す）': '動作確認用（公開前に削除）',
}
NOTES = {
    '八ヶ岳はラフの文': '八ヶ岳はラフの文章を使用しています',
    'ラフは「山神の全身とひとこと」とだけ': 'ラフでは「山神の全身とひとこと」との記載のみでした',
    '3柱共通。山神ごとに変えるなら3つ': '3柱共通の文章です。山神ごとに変える場合は3種類ご用意ください',
    '画面に「（仮の文）」と出ている': '現在、画面に「（仮の文）」と表示しています',
    '見出し「体に異変…！」は一問一答で決定済み': '見出し「体に異変…！」は決定済みです',
    '見出し「迷った…！」は一問一答で決定済み': '見出し「迷った…！」は決定済みです',
    '雷はラフの文「急な雨…！雷も！これ以上は進めないよ」。倒木・増水・仲間の不調は一問一答の項目名から自作':
        '雷はラフの文章（急な雨…！雷も！これ以上は進めないよ）を使用しています。倒木・増水・仲間の体調不良は当方で作成しました',
    '10月の修正指示の「ご利益」（出来事の1つ）': '10月の修正指示にある「ご利益」の出来事です',
    '1行目はラフの文': '1行目はラフの文章です',
    '1行目「わたしは八ヶ岳」はラフの文': '1行目「わたしは八ヶ岳」はラフの文章です',
    'このあと名前と体重の入力': 'このあと名前と体重の入力画面に進みます',
    'メニューから見直したとき': 'メニューからオープニングを見直したときに表示します',
    'ラフの山探索の初回説明をもとに書いた': 'ラフの山探索の初回説明をもとに作成しました',
    '1行目はラフの先輩のあいさつ': '1行目はラフの先輩のあいさつです',
    '1行目はラフの先輩の文': '1行目はラフの先輩の文章です',
    'ラフ p28 のあいさつの一部': 'ラフ p.28 のあいさつの一部です',
    'ラフは先輩ミニ⑤⑦の指定だけ': 'ラフでは先輩ミニ⑤⑦の指定のみでした',
    'ラフは先輩ミニ⑧⑩の指定だけ': 'ラフでは先輩ミニ⑧⑩の指定のみでした',
    '2行目はラフ p104 の文をもとに': '2行目はラフ p.104 の文章をもとに作成しました',
    'ラフ p104 の文をもとに': 'ラフ p.104 の文章をもとに作成しました',
}

def scene(v):
    if not v: return v
    for k, ja in SCENES.items():
        if v.startswith(k + '（'):
            return ja + v[len(k):]
    return v

def note(v):
    if not v: return ''
    if v not in NOTES:
        raise SystemExit(f'備考の言い換えがありません: {v}')
    return NOTES[v]

HEAD = PatternFill('solid', fgColor='FF8A6A45')
FILL = PatternFill('solid', fgColor='FFFFF6D6')
thin = Side(style='thin', color='FFD9C7A5')
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
wrap = Alignment(wrap_text=True, vertical='top')

def sheet(ws, header, data, widths, fill_col):
    ws.append(header)
    for c in ws[1]:
        c.font = Font(bold=True, color='FFFFFFFF'); c.fill = HEAD; c.border = BOX
        c.alignment = Alignment(vertical='center', wrap_text=True)
    for r in data: ws.append(r)
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = wrap; c.border = BOX
            if c.column == fill_col: c.fill = FILL
    for i, w in enumerate(widths): ws.column_dimensions[chr(65 + i)].width = w
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = ws.dimensions

wb = Workbook()
ws = wb.active
ws.title = 'ご記入にあたって'
for line in [
    '山アプリ 仮の文章一覧（2026年11月30日時点）',
    '',
    '資料に記載がなかったため、当方で仮の文章を入れている箇所の一覧です。',
    '「文章」シートと「装備アドバイス」シートの黄色の列に、差し替え後の文章をご記入ください。',
    '空欄の行は、現在の文章のままとさせていただきます。',
    '改行を入れたい箇所は、セル内で改行してください（Alt＋Enter、MacはOption＋Enter）。',
]:
    ws.append([line])
ws['A1'].font = Font(bold=True, size=14)
ws.column_dimensions['A'].width = 90

rows = []
for r in src['仮の文'].iter_rows(min_row=2, values_only=True):
    no, kind, screen, item, text, origin, prio, _, _, memo = r
    rows.append([no, kind, screen, scene(item), text, ORIGIN[origin], prio, '', note(memo)])
sheet(wb.create_sheet('文章'),
      ['No', '区分', '画面', '場面・項目', '現在の文章', '種別', '優先度', '差し替え後の文章（ご記入ください）', '備考'],
      rows, [5, 14, 20, 30, 50, 20, 7, 50, 40], 8)

eq = []
for r in src['装備アドバイス'].iter_rows(min_row=2, values_only=True):
    no, cat, name, price, text, _, _ = r
    eq.append([no, cat, name, price, text, ''])
sheet(wb.create_sheet('装備アドバイス'),
      ['No', 'カテゴリ', '装備', '価格（pt）', '現在のアドバイス（仮）', '差し替え後の文章（ご記入ください）'],
      eq, [5, 12, 26, 10, 60, 60], 6)

wb.properties.creator = '花緑青製作'
wb.properties.lastModifiedBy = '花緑青製作'
wb.properties.title = '山アプリ 仮の文章一覧'
wb.save(OUT)
print(len(rows), len(eq))
