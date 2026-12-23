"""Retail Task 4. Build a baseline and compare three illustrative margin decisions."""
from argparse import ArgumentParser
from dataclasses import dataclass
from decimal import Decimal as D, ROUND_HALF_UP
from itertools import combinations
from pathlib import Path
from task1_cleaning import clean_records, read_raw, save_csv

ROOT = Path(__file__).resolve().parent
INPUT, OUTPUT = ROOT / "input", ROOT / "output"
RAW = INPUT / "retail-sales-raw.csv"
CATEGORIES = ("Office", "Accessories", "Electronics", "Home")
ZERO = D("0")


def fmt(x, places=2):
    if x is None:
        return "N/A"
    amount = D(x).quantize(D(1).scaleb(-places), rounding=ROUND_HALF_UP)
    return str(amount if amount else abs(amount))


def pct(n, d):
    return 100 * n / D(d) if d else None


def write_table(name, records):
    OUTPUT.mkdir(exist_ok=True)
    save_csv(OUTPUT / name, list(records[0]), records)


@dataclass(frozen=True)
class Order:
    oid: str
    category: str
    date: str
    returned: int
    value: D
    cost: D


@dataclass(frozen=True)
class Totals:
    orders: int
    returns: int
    sales: D
    cost: D

    @property
    def profit(self):
        return self.sales - self.cost

    @property
    def margin(self):
        return pct(self.profit, self.sales)

    @property
    def return_rate(self):
        return pct(self.returns, self.orders)


def load(path=RAW):
    raw = read_raw(path)
    accepted, held, log = clean_records(raw)
    rows, seen = [], set()
    for item in accepted:
        oid = item["order_id"]
        if not oid.strip() or oid in seen:
            raise ValueError("Every valid order must have one unique ID")
        seen.add(oid)
        if item["category"] not in CATEGORIES or not item["region"].strip():
            raise ValueError("Invalid category or region")
        qty, cost = int(item["quantity"]), D(item["unit_cost"])
        if not cost.is_finite() or cost < 0 or cost != cost.quantize(D(".01")):
            raise ValueError("Invalid unit cost")
        rows.append(Order(oid, item["category"], item["date"], int(item["returned"]),
                          qty * D(item["unit_price"]), qty * cost))
    if not rows:
        raise ValueError("No valid orders")
    copies = sum(x["status"] == "duplicate" for x in log)
    if len(raw) != copies + len(held) + len(rows):
        raise ValueError("Source counts do not reconcile")
    return rows, log


def totals(rows):
    kept = [x for x in rows if not x.returned]
    return Totals(len(rows), len(rows)-len(kept), sum((x.value for x in kept), ZERO),
                  sum((x.cost for x in kept), ZERO))


def summarize(rows):
    return {"All": totals(rows), **{
        cat: totals([x for x in rows if x.category == cat]) for cat in CATEGORIES}}


def baseline_table(summary):
    return [dict(category=cat, valid_orders=t.orders, returned=t.returns,
                 kept=t.orders-t.returns, net_sales_cu=fmt(t.sales), cost_cu=fmt(t.cost),
                 gross_profit_cu=fmt(t.profit), gross_margin_pct=fmt(t.margin),
                 return_rate_pct=fmt(t.return_rate)) for cat,t in summary.items()]


def returned_electronics(rows):
    return [r for r in rows if r.category == "Electronics" and r.returned]


def returned_table(rows):
    return [dict(order_id=r.oid, date=r.date, value_if_kept_cu=fmt(r.value),
                 cost_if_kept_cu=fmt(r.cost), profit_if_kept_cu=fmt(r.value-r.cost))
            for r in returned_electronics(rows)]


def increment(base, ds, dc, fewer_returns=0):
    return Totals(base.orders, base.returns-fewer_returns, base.sales+ds, base.cost+dc)


def simulate(rows, cut=D("2"), price=D("1"), loss=D("0"), prevent=2):
    """cut, price and loss are percentages. prevent is a count of orders."""
    for x in (cut, price, loss):
        if not x.is_finite() or not 0 <= x <= 100:
            raise ValueError("Each percentage must be between 0 and 100")
    summary = summarize(rows)
    base, office, accessories = (summary[k] for k in ("All","Office","Accessories"))
    returned = returned_electronics(rows)
    if not isinstance(prevent, int) or not 0 <= prevent <= len(returned):
        raise ValueError(f"Prevented returns must be a whole number from 0 to {len(returned)}")
    if not base.sales:
        raise ValueError("Scenario comparisons require positive net sales")

    # Price and volume act together. Variable product cost follows units sold.
    ds_accessories = accessories.sales * ((1+price/100)*(1-loss/100)-1)
    dc_accessories = -accessories.cost * loss/100
    # Proportional recovery uses the face value and cost on returned rows only.
    # All historical returns count toward the return rate but have zero booked sales and cost.
    n = len(returned)
    ds_electronics = sum((r.value for r in returned), ZERO)*prevent/n if n else ZERO
    dc_electronics = sum((r.cost for r in returned), ZERO)*prevent/n if n else ZERO
    changes = {
        "Office": (ZERO, -office.cost*cut/100, 0),
        "Accessories": (ds_accessories, dc_accessories, 0),
        "Electronics": (ds_electronics, dc_electronics, prevent)
    }
    ranked = sorted(changes, key=lambda k: changes[k][0]-changes[k][1], reverse=True)
    actions = {
        "Office": f"{fmt(cut)}% lower unit cost, sales unchanged",
        "Accessories": (f"{fmt(price)}% higher prices, " +
                        (f"{fmt(loss)}% fewer units sold" if loss else "unit volume unchanged")),
        "Electronics": f"{prevent} fewer {'return' if prevent == 1 else 'returns'} at returned-order averages"
    }
    result = []
    for i, name in enumerate(ranked + ["Combined"], 1):
        if name == "Combined":
            ds,dc,ret = (sum(v[j] for v in changes.values()) for j in range(3))
        else:
            ds,dc,ret = changes[name]
        x = increment(base, ds, dc, ret)
        result.append(dict(rank=i if i<=3 else "", scenario=name,
            assumption=actions.get(name,"All three changes, no interactions"),
            extra_sales_cu=fmt(ds), change_in_cost_cu=fmt(dc), extra_profit_cu=fmt(ds-dc),
            total_sales_cu=fmt(x.sales), total_cost_cu=fmt(x.cost),
            total_profit_cu=fmt(x.profit), total_margin_pct=fmt(x.margin),
            change_in_margin_pp=fmt(x.margin-base.margin,3),
            total_returns=x.returns, total_return_rate_pct=fmt(x.return_rate)))
    return result


def sensitivity(rows):
    cases = [("Office",dict(cut=D("1"))),("Office",dict(cut=D("3"))),
             ("Accessories",dict(loss=D("1"))),("Accessories",dict(loss=D("3"))),
             ("Electronics",dict(prevent=1)),("Electronics",dict(prevent=3))]
    result = []
    for name, args in cases:
        v = next(x for x in simulate(rows,**args) if x["scenario"]==name)
        result.append({k:v[k] for k in ("scenario","assumption","extra_profit_cu",
                      "total_margin_pct","change_in_margin_pp")})
    return result


def pairs(rows):
    """A range of possible pairs from the 13 actual returns, with no probability claim."""
    base = totals(rows)
    result = []
    for a,b in combinations(returned_electronics(rows),2):
        x = increment(base,a.value+b.value,a.cost+b.cost,2)
        result.append(dict(order_1=a.oid,order_2=b.oid,
              extra_profit_cu=fmt(x.profit-base.profit),total_margin_pct=fmt(x.margin),
              change_in_margin_pp=fmt(x.margin-base.margin,4),
              margin_direction="higher" if x.margin > base.margin else
              "lower" if x.margin < base.margin else "unchanged"))
    return sorted(result,key=lambda r:D(r["extra_profit_cu"]))


def report(rows, log):
    write_table("baseline.csv",baseline_table(summarize(rows)))
    write_table("row-decisions.csv",log)
    write_table("electronics-returns.csv",returned_table(rows))
    write_table("recommendations.csv",simulate(rows))
    write_table("sensitivity.csv",sensitivity(rows))
    write_table("electronics-pairs.csv",pairs(rows))


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--office-cut", type=D, help="Office cost reduction in percent")
    p.add_argument("--price-rise", type=D, help="Accessories price rise in percent")
    p.add_argument("--volume-loss", type=D, help="Accessories volume lost in percent")
    p.add_argument("--prevent", type=int, help="Number of Electronics returns avoided")
    args=p.parse_args()
    rows, log = load()
    base = totals(rows)
    print("Retail profitability | Task 4 | Synthetic data | CU = currency units")
    print(f"{len(log)} original records, {len(rows)} valid, {base.returns} returned")
    print(f"Observed profit {base.profit:,.2f} CU, margin {fmt(base.margin)}%")
    options=dict(cut=args.office_cut,price=args.price_rise,loss=args.volume_loss,prevent=args.prevent)
    custom={k:v for k,v in options.items() if v is not None}
    result=simulate(rows,**custom)
    print("\nIllustrative changes before pilot expenses")
    print("  Proposal          Extra profit       Overall margin")
    for r in result:
        print(f"{str(r['rank']):1} {r['scenario']:12} {D(r['extra_profit_cu']):+10,.2f} CU"
              f"           {r['total_margin_pct']}%")
    if custom:
        print("What-if run only. Saved reports are unchanged.")
    else:
        report(rows, log)
        print("\nSaved the analysis in output. Run python validate.py to check it.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, ArithmeticError) as exc:
        raise SystemExit(f"Analysis stopped. {exc}") from None
