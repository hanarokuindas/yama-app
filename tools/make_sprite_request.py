"""標本イラストの作り直し依頼の一覧（クライアント送付用）を作る。
使い方: python3 tools/make_sprite_request.py src/data/encyclopedia.json src/assets/specimens docs/client/標本イラスト差し替えのお願い.xlsx"""
import json, os, re, sys
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side

ENC, DIR, OUT = sys.argv[1:4]
enc = {e['id']: e for e in json.load(open(ENC, encoding='utf-8'))}
ids = sorted((f[:-5] for f in os.listdir(DIR) if f.endswith('.webp')),
             key=lambda s: (re.match(r'[A-Z]+', s).group(), int(re.search(r'\d+', s).group())))

# 一覧を目で見て、体の一部が大きく欠けているもの（切り抜きで市松模様と一緒に消えた）
MISSING = {'A13', 'A20', 'A22', 'A25', 'B1', 'B3', 'B6', 'B14', 'B15', 'B32', 'B37', 'B40', 'B41',
           'C3', 'C8', 'C15', 'C21', 'C27', 'YAT1', 'YAT13', 'YAT16', 'YAT25'}
# 一覧を目で見て、市松模様が目立たないもの（同じ作り方なので、そろえるために念のため依頼する）
CLEAN = {'A10', 'A12', 'A14', 'A16', 'A17', 'A18', 'A19', 'A21', 'A24', 'A26', 'A4', 'A9',
         'B10', 'B12', 'B16', 'B17', 'B18', 'B19', 'B4', 'B8', 'C14', 'C18', 'C29', 'C30', 'C4', 'C9', 'YAT14'}
AREA = {'rock': '岩場', 'trail': '登山道', 'meadow': '草原'}

HEAD = PatternFill('solid', fgColor='FF8A6A45')
RED = PatternFill('solid', fgColor='FFFBEBEB')
thin = Side(style='thin', color='FFD9C7A5')
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)

wb = Workbook()
ws = wb.active
ws.title = 'お願い'
for line in [
    '山アプリ 標本イラスト差し替えのお願い（2026年12月）',
    '',
    'ゲーム内の標本イラストの多くで、背景の白黒の市松模様（透明を表す模様）が画像そのものに描き込まれています。',
    'そのためゲーム画面では、イラストのまわりや足元に市松模様が残ったり、切り抜きの際に体の一部が欠けたりしています。',
    'お手数ですが、「対象一覧」シートのイラストを、下記の形式で書き出し直していただけますでしょうか。',
    '',
    '■ 形式',
    '・PNG形式で、背景を透明（アルファチャンネル付き）にしたもの',
    '・市松模様・白・黒などの背景色が入っていないこと（画像編集ソフトで開いたとき、背景が透明として表示されること）',
    '・正方形、1辺1024px以上',
    '・ファイル名は「対象一覧」の「ファイル名」のとおり（例：A1.png）',
    '・足元の影を付ける場合は、半透明の影としてください',
    '',
    '■ 優先度',
    '・「高」は体の一部が欠けているもの、「中」は市松模様が残っているもの、「低」は目立たないものの同じ作り方のものです。',
    '・すべて同じ方法で書き出していただけると、見た目がそろうため助かります。',
]:
    ws.append([line])
ws['A1'].font = Font(bold=True, size=14)
ws.column_dimensions['A'].width = 100

ws = wb.create_sheet('対象一覧')
ws.append(['No', 'ファイル名', '名前', '分類', '症状', '優先度', '納品済み（ご記入ください）'])
for c in ws[1]:
    c.font = Font(bold=True, color='FFFFFFFF'); c.fill = HEAD; c.border = BOX
for i, sid in enumerate(ids, 1):
    e = enc.get(sid, {})
    kind = '八ヶ岳の限定アイテム' if sid.startswith('YAT') else AREA.get(e.get('area'), '')
    miss = sid in MISSING
    if miss:
        sym, prio = '体の一部が欠けている・市松模様が残っている', '高'
    elif sid in CLEAN:
        sym, prio = '目立たないが、同じ作り方のため念のため', '低'
    else:
        sym, prio = '市松模様が残っている（周囲・足元）', '中'
    ws.append([i, f'{sid}.png', e.get('name', ''), kind, sym, prio, ''])
    if miss:
        for c in ws[ws.max_row]: c.fill = RED
for row in ws.iter_rows():
    for c in row:
        c.border = BOX; c.alignment = Alignment(vertical='top', wrap_text=True)
for col, w in zip('ABCDEFG', [5, 14, 24, 18, 36, 8, 22]):
    ws.column_dimensions[col].width = w
ws.freeze_panes = 'A2'
ws.auto_filter.ref = ws.dimensions

wb.properties.creator = wb.properties.lastModifiedBy = '花緑青製作'
wb.properties.title = '標本イラスト差し替えのお願い'
wb.save(OUT)
print(len(ids), sum(1 for s in ids if s in MISSING))
