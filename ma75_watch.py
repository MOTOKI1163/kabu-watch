# 75日線の見張り（平日の夕方にGitHubで自動実行）
# 合図あり＝終値が75日線を下から上に抜けた＋75日線が上向き（20営業日前より高い）
#          ＋その日の売買代金が直前60営業日の平均の2倍以上
# 売買代金は「終値×出来高」で計算した近い値
import csv, os
import pandas as pd
import yfinance as yf

COLS = ['コード', '会社名', '日付', '終値', '75日線', '75日線の向き', '線との位置',
        '当日の売買代金(億円)', '60日平均(億円)', '倍率', '判定', '最後に合図が出た日', 'メモ']

items = []
for line in open('codes.txt', encoding='utf-8'):
    line = line.strip()
    if not line or line.startswith('#'):
        continue
    code, name = (line.split(',', 1) + [''])[:2]
    items.append((code.strip(), name.strip()))

last_sig = {}
if os.path.exists('history.csv'):
    for r in csv.DictReader(open('history.csv', encoding='utf-8')):
        if r.get('判定') == '合図あり':
            last_sig[r['コード']] = r['日付']

rows, new_hist = [], []
for code, name in items:
    try:
        df = yf.download(code + '.T', period='9mo', interval='1d',
                         auto_adjust=False, progress=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df.dropna(subset=['Close'])
        c = df['Close'].astype(float)
        val = (df['Volume'].astype(float) * c)
        ma = c.rolling(75).mean()
        if len(df) < 100 or pd.isna(ma.iloc[-1]) or pd.isna(ma.iloc[-21]):
            raise ValueError('データ不足')
        d = df.index[-1].strftime('%Y-%m-%d')
        close, m = float(c.iloc[-1]), float(ma.iloc[-1])
        up = m > float(ma.iloc[-21])
        avg60 = float(val.iloc[-61:-1].mean())
        today = float(val.iloc[-1])
        ratio = today / avg60 if avg60 else 0.0
        cross = close > m and float(c.iloc[-2]) <= float(ma.iloc[-2])
        if cross and up and ratio >= 2:
            j = '合図あり'
        elif cross:
            j = '合図に近い'
        else:
            j = '合図なし'
        if j == '合図あり':
            last_sig[code] = d
        r = {'コード': code, '会社名': name, '日付': d, '終値': round(close, 1),
             '75日線': round(m, 1), '75日線の向き': '上' if up else '下',
             '線との位置': '線の上' if close > m else '線の下',
             '当日の売買代金(億円)': round(today / 1e8, 2), '60日平均(億円)': round(avg60 / 1e8, 2),
             '倍率': round(ratio, 2), '判定': j, '最後に合図が出た日': last_sig.get(code, ''), 'メモ': ''}
        rows.append(r)
        if j != '合図なし':
            new_hist.append(r)
    except Exception as e:
        rows.append({'コード': code, '会社名': name, '日付': '?', '終値': '?', '75日線': '?',
                     '75日線の向き': '?', '線との位置': '?', '当日の売買代金(億円)': '?',
                     '60日平均(億円)': '?', '倍率': '?', '判定': '?',
                     '最後に合図が出た日': last_sig.get(code, ''), 'メモ': str(e)[:80]})

with open('signals.csv', 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=COLS)
    w.writeheader()
    w.writerows(rows)

exists = os.path.exists('history.csv')
with open('history.csv', 'a', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=COLS)
    if not exists:
        w.writeheader()
    w.writerows(new_hist)

print(open('signals.csv', encoding='utf-8').read())
