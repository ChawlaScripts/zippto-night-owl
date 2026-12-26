import pandas as pd, re
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate,Paragraph,Table,Spacer
from reportlab.lib.styles import getSampleStyleSheet
S=getSampleStyleSheet(); S['BodyText'].fontSize=9.5; S['BodyText'].leading=12.5
def pdf(md,path):
    story=[]; rows=[]
    def flush():
        if rows:
            t=Table([[Paragraph(c,S['BodyText']) for c in r] for r in rows])
            t.setStyle([('GRID',(0,0),(-1,-1),.4,'grey'),('BACKGROUND',(0,0),(-1,0),'#e8e8e8'),('VALIGN',(0,0),(-1,-1),'TOP')])
            story.extend([t,Spacer(1,6)]); rows.clear()
    for l in md.split('\n'):
        if l.startswith('|'):
            if not set(l)<=set('|-: '): rows.append([c.strip() for c in l.strip('|').split('|')])
            continue
        flush()
        if l.startswith('# '): story.append(Paragraph(l[2:],S['Heading1']))
        elif l.startswith('## '): story.append(Paragraph(l[3:],S['Heading2']))
        elif l.startswith('- '): story.append(Paragraph(l[2:],S['BodyText'],bulletText='•'))
        elif l: story.append(Paragraph(l,S['BodyText']))
    flush(); SimpleDocTemplate(path,pagesize=A4,leftMargin=45,rightMargin=45,topMargin=35,bottomMargin=35).build(story)
memo="""# CFO memo: Zippto night delivery
## Decision
Stop free night delivery now. Pause nights in Gurugram and Hyderabad. Keep Bengaluru at Rs 25 delivery. Run Mumbai at Rs 25 on a 4-week test: stay only if it averages at least 38 orders per store-night.
## Evidence (28 Sep to 22 Nov, 56 nights)
- Nights lose money: Rs -21.52 per night order against Rs +97.17 by day, a net loss of Rs 6.32 lakh. Orders cover rider and packaging, but average 33 per store-night against a break-even of about 47 at the current mix.
- Free delivery did not build a lasting habit: night orders per user rose 14.85% overall, but the lift fell from 37% in week 1 to 0% in week 8. Night contribution per assigned user (before store cost) fell 31%.
- Cities differ. With everyone paying Rs 25 (projected from the control group), net per store-night is:
| City | Net per store-night, Rs |
| Bengaluru | about +300 |
| Mumbai | about 0 (-40 to +70) |
| Gurugram | about -990 |
| Hyderabad | about -920 |
## Expected effect
Pausing the two cities avoids roughly Rs 2.3 lakh of loss per 30 nights, if store cost is fully avoidable.
## Risks
- Night access may support day ordering. The experiment tested the fee, not closing nights. Night users' day orders show no clear change, but that comparison is not causal.
- Refunds are not deducted in the margin formula. Deducting them in full would turn Bengaluru negative too.
- Projections assume control-group behaviour carries over and the Rs 2,300 store cost and rider rates stay fixed.
- Only 8 weeks of data: seasonality and slower habit effects are unmeasured.
"""
pdf(memo,'out/cfo_memo.pdf')
ex=pd.read_csv('out/experiment.csv',index_col=0); nv=pd.read_csv('out/novelty.csv')
def tab(h,rows): return '\n'.join('| '+' | '.join(map(str,r))+' |' for r in [h]+rows)
ans=open('out/answers.md').read()
report=f"""# Zippto Night Owl: analysis report
## M1 Data quality
| Issue | Rows affected | Fix |
| UTC mixed with IST (legacy_pos, ending Z) | 102,224 | Add 5h30 before any date or hour logic |
| Duplicate rows (3,579 sale/cancel, 123 refund) | 3,702 | Removed after converting time and dropping raw city |
| City spellings (13 variants of 4 cities) | 102,359 non-standard | City taken from store_id; 0 disagreements with mapped spelling |
| Test orders (C_TEST_QA, GMV Rs 1) | 917 raw, 900 after dedup | Removed |
| Refunds as negative rows | 10,005 after dedup | Netted onto the original order; not counted as orders |
| Cancelled orders | 8,661 non-test | Excluded |
Row counts: 340,249 raw, 336,547 after dedup, 335,647 after tests, 325,642 after moving refunds to a column, 316,981 delivered.
## M2 Unit economics
Net revenue = 22% x (GMV - discount) + delivery fee. Margin = net revenue - rider cost by IST hour - Rs 7 packaging - night store cost. Store cost is Rs 2,300 x 16 night stores x 56 nights = Rs 20.61 lakh; every store-night had at least one order.
| Hour band | Bengaluru | Gurugram | Hyderabad | Mumbai |
| 00-04 night | -1.77 | -50.65 | -52.14 | -9.41 |
| 04-12 | 97.70 | 98.12 | 96.94 | 97.62 |
| 12-17 | 99.50 | 99.33 | 98.11 | 98.39 |
| 17-22 | 96.97 | 98.04 | 97.99 | 97.74 |
| 22-24 | 88.85 | 90.26 | 91.37 | 90.41 |
Night orders are not margin-positive after store cost. Sensitivity: deducting 22% of refunds gives Rs -24.36 per night order; deducting full refunds gives Rs -34.44.
## M4 Experiment
Randomisation: 21,098 free and 20,902 control (sample ratio p=0.34), city mix p=0.49, pre-launch orders p=0.83. Intervals are 95% normal approximations; per-order ratios use the delta method, clustered by user. Margin here is before fixed store cost.
"""+tab(['Metric','Free','Control','Difference (95% CI)','p'],[[i,f"{r.free:.4g}",f"{r.control:.4g}",f"{r['diff']:.4g} ({r.lo:.4g} to {r.hi:.4g})",f"{r.p:.3g}"] for i,r in ex.iterrows()])+"""
Novelty check: the weekly lift in night orders per user. Its slope is significantly negative (p below 0.001).
"""+tab(['Week','Lift %','Difference (95% CI)'],[[int(r.week),f"{r.lift_pct:.1f}",f"{r['diff']:.4f} ({r.lo:.4f} to {r.hi:.4f})"] for _,r in nv.iterrows()])+"""
Could it be wrong? Users share stores and riders, so groups may affect each other. Eight weeks is short, many metrics were tested, and a zero lift in one final week still allows a small effect either way. The test says nothing about removing night delivery.
## Bonus
- Day orders: free delivery changed day orders by +0.95% (p=0.28). Night users and others placed similar day orders before and after launch, so there is no clear evidence of extra day demand.
- Forecast: about 3,570 night orders a week for the next 4 weeks (day-of-week average of the last 28 days; 14-day backtest error 3.7%). It assumes no change in pricing or coverage.
## Decision
See the CFO memo.
"""
pdf(report+"\n"+re.sub(r'```sql\n(.*?)```',lambda m:'\n'.join(m[1].replace('<','&lt;').split('\n')),ans,flags=re.S).replace('# Answer table','## M3 Answer table and queries'),'out/report.pdf')
