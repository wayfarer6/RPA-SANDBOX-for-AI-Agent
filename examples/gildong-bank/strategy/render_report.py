"""Render bilingual, read-only decision evidence. Does not operate either bank."""
import argparse
import html
import json
from pathlib import Path


def label(ko,en):
    return f'<span data-ko="{html.escape(ko,quote=True)}" data-en="{html.escape(en,quote=True)}">{html.escape(ko)}</span>'


def won(value):
    return '—' if value is None else f'{value:,} KRW'


def card(result,title_ko,title_en):
    chosen=next((c for c in result['candidates'] if c['eligible'] and c['expected_delta_krw']==result['expected_delta_krw']),None)
    move=result['decision']=='move'
    out=f'<section class="card" id="{result["decision"]}"><h2>{label(title_ko,title_en)}</h2>'
    out+=f'<p class="status {"move" if move else "keep"}">{label("이동 · 새 예금 가입" if move else "유지 · 거래하지 않음", "MOVE · open replacement deposit" if move else "KEEP · no transaction")}</p>'
    rows=[('원금','Principal',won(result['amount_krw'])),('자금 필요일','Liquidity deadline',result['horizon']),
          ('기존 예금 만기이자','Keep: contractual maturity interest',won(result['keep_maturity_interest_krw'])),
          ('현재 해지 지급이자','Early-redemption interest',won(result['early_redemption_interest_krw'])),
          ('포기하는 약정이자','Contract interest forgone',won(result['forgone_contract_interest_krw'])),
          ('후보 예금 만기이자','Best eligible replacement interest',won(chosen['expected_interest_krw']) if chosen else '—'),
          ('수수료','Fees',won(result['fees_krw'])),('이동 예상 순이익','Projected gain from switching',won(result['expected_delta_krw']))]
    out+='<dl>'+''.join(f'<dt>{label(ko,en)}</dt><dd>{html.escape(str(value))}</dd>' for ko,en,value in rows)+'</dl>'
    out+='<h3>'+label('후보 상품 검토','Candidate review')+'</h3><table><thead><tr><th>'+label('상품','Product')+'</th><th>'+label('연 금리','Annual rate')+'</th><th>'+label('만기','Maturity')+'</th><th>'+label('조건','Eligibility')+'</th></tr></thead><tbody>'
    for c in result['candidates']:
        reason=label('가능','Eligible') if c['eligible'] else label('자금 필요일 초과' if 'maturity_after_liquidity_deadline' in c['reasons'] else '조건 미충족','Past liquidity deadline' if 'maturity_after_liquidity_deadline' in c['reasons'] else 'Requirements not met')
        out+=f'<tr><td>{html.escape(c["bank"])} · {c["term_months"]}m</td><td>{html.escape(str(c["annual_rate_percent"]))}%</td><td>{c["maturity"]}</td><td>{reason}</td></tr>'
    out+='</tbody></table>'
    if move:
        out+='<p class="reason">'+label('같은 소유자 · 같은 만기일. 새 예금의 추가 이자가 해지 손실을 상쇄하고 최소 이득 1,000원을 넘습니다.','Same owner and calendar maturity. The replacement interest covers redemption loss and exceeds the KRW 1,000 minimum gain.')+'</p>'
    else:
        out+='<p class="reason">'+label('12개월 상품은 자금 필요일을 넘습니다. 가능한 3개월 상품으로 옮겨도 해지 손실을 회복하지 못하므로 기존 예금을 유지합니다.','The 12-month offer misses the liquidity deadline. The eligible 3-month offer cannot recover redemption loss, so retain the existing contract.')+'</p>'
    return out+'</section>'


def render(live,hold):
    return '''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Deposit decision review</title><style>
*{box-sizing:border-box}body{margin:0;background:#eef3f7;color:#172e40;font:17px/1.5 Arial,"Malgun Gothic",sans-serif}.wrap{max-width:1500px;margin:auto;padding:24px}header{background:#153b50;color:white}.top{display:flex;justify-content:space-between;align-items:center}h1{margin:0;font-size:31px}header p{margin:8px 0 0;color:#d6e4eb}button,a{font:inherit;padding:8px 15px;border-radius:5px;border:1px solid #b9cbd5;background:white;color:#163a50;cursor:pointer;text-decoration:none}.grid{display:grid;grid-template-columns:1fr 1fr;gap:22px}.card{background:white;border:1px solid #cdd9e1;border-radius:10px;padding:22px}h2{font-size:23px;margin:0 0 10px}h3{font-size:18px;margin:20px 0 8px}.status{font-size:24px;font-weight:bold;padding:12px 16px;border-radius:6px;margin:10px 0 20px}.move{background:#e5f5ed;color:#086444}.keep{background:#fff1d7;color:#775000}dl{display:grid;grid-template-columns:1fr auto;gap:6px 20px;margin:0}dt{color:#425c6d}dd{margin:0;text-align:right;font-weight:600;font-variant-numeric:tabular-nums}dl dt:nth-last-of-type(1),dl dd:last-child{border-top:2px solid #bccdd8;padding-top:10px;margin-top:5px;font-size:20px}table{border-collapse:collapse;width:100%;font-size:14px}th,td{text-align:left;padding:8px 5px;border-bottom:1px solid #dce5eb}th{background:#edf3f7}.reason{background:#f3f7fa;padding:14px;border-left:4px solid #527e96;margin-bottom:0;font-size:16px}.note{color:#466173;font-size:15px;margin:15px 0}footer{padding-bottom:20px}@media(max-width:900px){.grid{grid-template-columns:1fr}}
</style></head><body><header><div class="wrap"><div class="top"><h1>'''+label('금리가 높아도 옮겨야 할까요?','Should the agent move the deposit?')+'''</h1><button id="lang">English</button></div><p>'''+label('가상 은행 · 같은 기간의 순이익과 유동성 조건을 비교한 의사결정 기록','Fictional banks · decision evidence comparing net return and liquidity constraints')+'''</p></div></header><main class="wrap"><p class="note">'''+label('상황 A는 실제 UI 실행 대상, 상황 B는 180일 보유를 가정한 계산 예시이며 거래하지 않습니다.','Scenario A is the live UI case. Scenario B models 180 days already held; it performs no transaction.')+'''</p><div class="grid">'''+card(live,'상황 A · 당일 가입한 2.9% 예금','Scenario A · newly opened 2.9% deposit')+card(hold,'상황 B · 180일 보유한 2.9% 예금','Scenario B · 2.9% deposit held for 180 days')+'''</div><p class="note">'''+label('계산 범위: 교체 예금 1개, 고정 자금 필요일, 남은 현금 이자 0%, 반복 재예치 미가정, 세금 없는 실습. 예상이자는 확정 수익이 아닙니다. 실제 지급은 경과시간과 원 단위 절사에 따라 달라집니다.','Model: one replacement, fixed liquidity deadline, idle cash earns zero, no rollover chain, no simulated tax. Interest is projected, not realized; settlement depends on elapsed time and whole-won rounding.')+'''</p></main><footer class="wrap"><a href="financial_rates.html?lang=en">'''+label('금리 비교표','Rate comparison table')+'''</a></footer><script>
let en=new URLSearchParams(location.search).get('lang')==='en';
function paint(){document.documentElement.lang=en?'en':'ko';document.querySelectorAll('[data-ko]').forEach(n=>n.textContent=n.dataset[en?'en':'ko']);document.getElementById('lang').textContent=en?'한국어':'English';document.querySelector('footer a').href='financial_rates.html?lang='+(en?'en':'ko')}
document.getElementById('lang').onclick=()=>{en=!en;paint()};paint();
</script></body></html>'''


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('live',type=Path);p.add_argument('hold',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    a.output.write_text(render(json.loads(a.live.read_text()),json.loads(a.hold.read_text())),encoding='utf-8')
