"""Refresh the offline viewer from the experiment CSV files."""
import csv
import json
import re
from pathlib import Path
from statistics import mean


def refresh(root):
    def read(name):
        with (root / 'sonuclar' / name).open(encoding='utf-8-sig', newline='') as stream:
            return list(csv.DictReader(stream))

    rows = read('tahminler.csv')
    test = rows[-1320:]
    data = {'levels': [float(r['gercek_kWh']) for r in rows[-1488:]]}
    for key, model in [('ar','AR24'), ('xg','Boost'), ('rf','RF'), ('lstm','LSTM')]:
        columns = [c for c in rows[0] if c.startswith(model + '_')]
        data[key] = [mean(float(r[c]) for c in columns) for r in test]
    names = {'AR24':'AR(24)', 'Base':'Önceki saat', 'LSTM':'LSTM',
             'Boost':'Gradyan artırmalı ağaçlar', 'RF':'Random Forest'}
    table = []
    for r in sorted(read('ozet.csv'), key=lambda r: float(r['MAE'])):
        if r['donem'] == 'test':
            fields = [names[r['model']], format(float(r['MAE']), '.2f'),
                      format(float(r['RMSE']), '.2f'), format(float(r['R2']), '.3f')]
            table.append('<tr>' + ''.join('<td>'+v.replace('.',',')+'</td>' for v in fields) + '</tr>')
    path = root / 'ABR_Enerji_Tahmini.html'
    html = path.read_text(encoding='utf8')
    html, n = re.subn(r'^const data=.*?;$', 'const data='+json.dumps(data,separators=(',',':'))+';',
                      html, flags=re.MULTILINE)
    html, m = re.subn(r'(<h2>Nihai test sonuçları</h2>.*?<tbody>).*?(</tbody>)',
                      lambda match: match[1]+''.join(table)+match[2], html, count=1)
    if (n,m) != (1,1):
        raise ValueError('Arayüzde veri alanı bulunamadı.')
    temporary = path.with_suffix('.html.tmp')
    temporary.write_text(html.replace('XGBoost yaklaşımı', names['Boost']), encoding='utf8')
    temporary.replace(path)


if __name__ == '__main__':
    refresh(Path(__file__).resolve().parent)
