"""Reproduce tests in the supplied CSV template using Python's standard library only."""
import csv
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import Counter
from itertools import combinations
from statistics import mean
from analyze import (ROOT, OUTPUT, INPUT, RAW, load, totals, simulate, summarize,
                     baseline_table, sensitivity, pairs, returned_table)
from task1_cleaning import save_csv, FIELDS

EVIDENCE = ROOT / "evidence"


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def check(ok, text):
    if not ok:
        raise ValueError(text)


def reject(call):
    try:
        call()
    except ValueError as e:
        return str(e)
    return "Invalid input accepted"


def normal():
    t = totals(load()[0])
    return (f"{t.orders} valid, {t.returns} returns, {t.sales:.2f} sales, "
            f"{t.profit:.2f} profit, {t.margin:.2f}% margin")


def absent():
    with TemporaryDirectory() as tmp:
        file = Path(tmp)/"synthetic.csv"
        one=reject(lambda:load(file))
        file.write_bytes(b"")
        two=reject(lambda:load(file))
        save_csv(file,FIELDS,[])
        return ", ".join([one,two,reject(lambda:load(file))])


def invalid():
    with TemporaryDirectory() as tmp:
        file = Path(tmp)/"bad-flag.csv"
        save_csv(file, FIELDS, [dict(read(RAW)[0],returned="2")])
        return reject(lambda:load(file))


def population():
    rows, log = load()
    count = Counter(i["status"] for i in log)
    reasons = [i["reason"] for i in log]
    check(sum("invalid date" in r for r in reasons)==10 and
          sum("missing unit_price" in r for r in reasons)==8 and
          sum(" and " in r for r in reasons)==1,"Different exclusion counts")
    check((min(x.date for x in rows),max(x.date for x in rows)) ==
          ("2026-01-01","2026-05-30"),"Dates changed")
    return (f"{len(log)} = {count['accepted']} valid + {count['duplicate']} copies + "
            f"{count['quarantined']} excluded, {reasons.count('standardized category')} labels cleaned")


def dashboard():
    groups=summarize(load()[0])
    ref=[r for r in read(INPUT/"task3-reconciliation.csv") if r["month"]==r["region"]=="All"]
    check(len(ref)==len(groups) and set(groups)=={r["category"] for r in ref},"Missing reference")
    lines=[]
    for r in ref:
        k=r["category"]
        t=groups[k]
        for metric,val in [("count",t.orders),("returns",t.returns),("sales",t.sales),
                           ("profit",t.profit),("margin",t.margin/100),("rate",t.return_rate/100)]:
            expected=D(r["dashboard_"+metric])
            actual=D(val).quantize(D(".0000000001")) if metric in ("rate","margin") else D(val)
            lines.append(dict(category=k,metric=metric,task3=str(expected),task4=str(actual),
                              status="PASS" if actual==expected else "FAIL"))
    save_csv(EVIDENCE/"dashboard-check.csv",list(lines[0]),lines)
    return f"{sum(v['status']=='PASS' for v in lines)}/{len(lines)} KPI comparisons agree"


def cents(x):
    return x.quantize(D(".01"),rounding=ROUND_HALF_UP)


def impact_check():
    # Independent hand-calculation bases from the Task 3 dashboard and returned order values.
    rec=read(OUTPUT/"recommendations.csv")
    expected=[("Office",D("0"),D("-113954.95")*2/100),
              ("Accessories",D("155730")/100,D("0")),
              ("Electronics",D(20090)*2/13,D("11806.74")*2/13)]
    expected.append(("Combined",sum(x[1] for x in expected),sum(x[2] for x in expected)))
    check(len(rec)==4,"Unexpected scenarios")
    for i,(name,ds,dc) in enumerate(expected):
        r=rec[i]
        check(r["scenario"]==name and r["rank"]==(str(i+1) if i<3 else ""),"Rank mismatch")
        s=D("699180")+ds
        c=D("454517.12")+dc
        g=s-c
        for field,val in [("extra_sales_cu",ds),("change_in_cost_cu",dc),("extra_profit_cu",ds-dc),
                          ("total_sales_cu",s),("total_cost_cu",c),("total_profit_cu",g),
                          ("total_margin_pct",100*g/s)]:
            check(cents(val)==D(r[field]),name+" failed for "+field)
        check(D(r["change_in_margin_pp"])==
              (100*(g/s-D("244662.88")/699180)).quantize(D(".001")),"Wrong margin change")
    return ", ".join(r["extra_profit_cu"] for r in rec)+" CU"


def zero_case():
    v=simulate(load()[0],cut=D(0),price=D(0),loss=D(0),prevent=0)
    check(all(D(r["extra_profit_cu"])==0 and r["total_margin_pct"]=="34.99" for r in v),
          "Zero input changed the baseline")
    return "No change in all four cases"


def bounds():
    rows=load()[0]
    return " / ".join([reject(lambda:simulate(rows, prevent=14)),
                       reject(lambda:simulate(rows, loss=D("-1")))])


def downside():
    t=read(OUTPUT/"sensitivity.csv")
    base=next(r for r in read(OUTPUT/"baseline.csv") if r["category"]=="Accessories")
    g,ds=D(base["gross_profit_cu"]),D(base["net_sales_cu"])/100
    impact=cents((g+ds)*D("0.97")-g)
    check(D(t[3]["extra_profit_cu"])==impact,"3% stress case differs")
    return f"Break-even volume loss {100*ds/(g+ds):.2f}%, 3% loss gives {impact} CU"


def returns():
    hist=read(OUTPUT/"electronics-returns.csv")
    saved=read(OUTPUT/"electronics-pairs.csv")
    check(len(hist)==13 and sum(D(r["value_if_kept_cu"]) for r in hist)==20090
          and sum(D(r["cost_if_kept_cu"]) for r in hist)==D("11806.74"),"Return amounts differ")
    source=D("244662.88")/699180
    scores={}
    for u,v in combinations(hist,2):
        ids=(u["order_id"],v["order_id"])
        s=sum(D(t["value_if_kept_cu"]) for t in (u,v))
        gp=s-sum(D(t["cost_if_kept_cu"]) for t in (u,v))
        scores[ids]=(gp,"lower" if gp/s<source else "higher" if gp/s>source else "unchanged")
    check(len(scores)==len(saved) and scores=={(r["order_1"],r["order_2"]):
          (D(r["extra_profit_cu"]),r["margin_direction"]) for r in saved},"Order pair differs")
    return (f"{len(scores)} pairs, {sum(v[1]=='lower' for v in scores.values())} dilute margin, "
            f"mean profit {mean([v[0] for v in scores.values()]):.2f} CU")


def files():
    rows, log=load()
    tables={"row-decisions":log,"baseline":baseline_table(summarize(rows)),
        "electronics-returns":returned_table(rows),"recommendations":simulate(rows),
        "sensitivity":sensitivity(rows),"electronics-pairs":pairs(rows)}
    for name,expected in tables.items():
        check(read(OUTPUT/(name+".csv"))==[{k:str(v) for k,v in r.items()} for r in expected],
              name+" changed or missing")
    return f"{len(tables)} saved tables match a fresh analysis"


def main():
    EVIDENCE.mkdir(exist_ok=True)
    results=read(INPUT/"validation-template.csv")
    tests=[
      ("Normal input",normal,"483 valid, 39 returns, 699180.00 sales, 244662.88 profit, 34.99% margin","output/baseline.csv, All"),
      ("Missing or empty input",absent,"Missing input file, Empty input file, No transaction rows","validate.py absent(), missing, empty and header-only files in a temporary folder"),
      ("Constraint violation",invalid,"Unexpected return flag on row 2","validate.py invalid(), temporary copy of row 2 with returned=2"),
      ("Source reconciliation",population,"525 = 483 valid + 25 copies + 17 excluded, 8 labels cleaned","output/row-decisions.csv"),
      ("Task 3 comparison",dashboard,"30/30 KPI comparisons agree","evidence/dashboard-check.csv, five groups with six measures each"),
      ("Ranking and profit impacts",impact_check,"2279.10, 1557.30, 1274.35, 5110.75 CU","output/recommendations.csv, independent calculations in impact_check()"),
      ("No intervention",zero_case,"No change in all four cases","validate.py zero_case(), all assumptions set to zero"),
      ("Assumption bounds",bounds,"Prevented returns must be a whole number from 0 to 13 / Each percentage must be between 0 and 100","validate.py bounds(), try 14 of 13 returns and negative volume loss"),
      ("Price sensitivity",downside,"Break-even volume loss 2.83%, 3% loss gives -92.97 CU","output/sensitivity.csv, Accessories"),
      ("Electronics return mix",returns,"78 pairs, 20 dilute margin, mean profit 1274.35 CU","output/electronics-pairs.csv and output/electronics-returns.csv"),
      ("Saved output check",files,"6 saved tables match a fresh analysis","validate.py files(), every row of all six output CSVs")
    ]
    lines=["Retail margin recommendations, Task 4","Simulated records. Amounts in currency units (CU).",""]
    for i,(title,fn,expected,evidence) in enumerate(tests):
        if i>=len(results):
            results.append(dict(test_id=f"T{i+1:02}",test_case=title))
        row=results[i]
        try:
            found=fn()
        except Exception as e:
            found=f"{type(e).__name__} {str(e).replace(str(ROOT),'.')}"
        result="PASS" if found==expected else "FAIL"
        row.update(expected=expected,observed=found,pass_fail=result,evidence=evidence)
        head=f"{row['test_id']} {result}  {row['test_case']}"
        print(head)
        lines.extend([head,"Expected  "+expected,"Observed  "+found,"Evidence  "+evidence,""])
    passed=sum(r["pass_fail"]=="PASS" for r in results)
    summary=f"{passed}/{len(results)} tests passed"
    print(summary)
    save_csv(EVIDENCE/"validation-results.csv",list(results[0]),results)
    (EVIDENCE/"test-log.txt").write_bytes(("\n".join(lines+[summary,""])).encode("utf-8"))
    if passed!=len(results):
        raise SystemExit("See evidence/test-log.txt for differences.")


if __name__=="__main__":
    main()
