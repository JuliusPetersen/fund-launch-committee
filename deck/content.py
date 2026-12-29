"""The five slides, with every figure taken from data/facts.json. build.py turns them into PowerPoint and PDF."""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
F = json.loads((ROOT / "data" / "facts.json").read_text())
R, K, HO = F["rules"], F["kinds"], F["holdout"]
SOURCE = "Source: CNMV fund files, January 2012 to August 2026, own calculation."
n = lambda v: f"{v:,}"
of = lambda a, b: f"{n(a)} of {n(b)}"
RULES = [("One review after three years, €25m", "year3"), ("One review after two years, €10m", "year2"),
         ("One review after one year, €5m", "one_low"), ("Rising bar after one, two and three years", "rising")]

SLIDES = [
    dict(title="Proposal: review new active funds after one year, with a rising bar",
         table=dict(x=0.6, y=1.85, widths=[2.5, 2.7, 3.0], header=["Age of the fund", "Bar, share of target", "Bar for a €100m target"],
                    rows=[["One year", "5%", "€5m"], ["Two years", "10%", "€10m"], ["Three years", "20%", "€20m"]]),
         text=dict(x=0.6, y=4.2, w=8.2, paras=[
             f"Why now and not after three years: of {F['floors']['5']['winners']} launches in Spain that got to €100m in years two to five, only one was below €5m after its first year.",
             "A fund below the bar comes back to the committee. The choice is a new sales plan with a date, a merger or a closure.",
             "Size opens the discussion. Performance, client promises and the rest of the range decide it."]),
         side=dict(head="What we ask for today", paras=[
             "Agreement to replay this rule on our own launches of the last ten years.",
             "No fund is closed on the basis of this paper."]),
         source="The bar counts client money only. Seed money is taken out first."),
    dict(title="A fund below 5% of its target after one year almost never got there",
         chart=dict(x=0.6, y=1.75, w=7.7, h=4.9, label="Share of launches that reached €100m by month 60, by assets after twelve months", unit="%",
                    cats=[(f"Below €{b['hi']}m" if b["lo"] == 0 else f"€{b['lo']}m to €{b['hi']}m") + f"  (n = {b['n']})" for b in F["bands"]],
                    vals=[round(100 * b["hits"] / b["n"], 1) for b in F["bands"]], strong=0),
         notes=[f"{n(F['floors']['5']['open'])} launches were still below €100m after twelve months. {F['floors']['5']['winners']} got there within five years.",
                f"Only {F['floors']['5']['missed']} of those {F['floors']['5']['winners']} came from the {F['bands'][0]['n']} funds below €5m.",
                "Assets were the best early sign I tested. The number of investors added nothing to it."],
         source=SOURCE + f" {n(F['launches'])} active launches in Spain, closed funds included."),
    dict(title="The rising bar saves more fund-years than one late review, with the same number of mistakes",
         chart=dict(x=0.6, y=1.75, w=7.7, h=4.9, label=f"Fund-years saved, of {n(R['rising']['spent'])} spent on funds that never reached €100m", unit="",
                    cats=[f"{name}  ({R[k]['missed']} stopped in error)" for name, k in RULES], vals=[R[k]["saved"] for _, k in RULES], strong=3),
         notes=[f"Both the late review and the rising bar would have stopped {R['rising']['missed']} of {R['rising']['successes']} later successes.",
                f"The later steps have a price. Compared with the first review alone they stop {F['steps']['missed']} more later successes and save another {F['steps']['saved']} fund-years.",
                "One fund-year is one fund run for one more year."],
         source=SOURCE + " Target €100m."),
    dict(title="It holds on newer funds, but a €5m bar is too low for a house with its own branches",
         table=dict(x=0.6, y=1.85, widths=[4.6, 3.0, 3.6], header=["Bar of €5m after one year", "Later successes stopped", "Stopped, never reached €100m"],
                    rows=[["Launched 2012 to 2016", of(HO["early5"]["missed"], HO["early5"]["winners"]), of(HO["early5"]["right"], HO["early5"]["never"])],
                          ["Launched 2017 to 2021", of(HO["late5"]["missed"], HO["late5"]["winners"]), of(HO["late5"]["right"], HO["late5"]["never"])],
                          ["Banks and insurers", of(K["network"]["5"]["missed"], K["network"]["5"]["winners"]), of(K["network"]["5"]["right"], K["network"]["5"]["never"])],
                          ["Platforms for outside advisers", of(K["platform"]["5"]["missed"], K["platform"]["5"]["winners"]), of(K["platform"]["5"]["right"], K["platform"]["5"]["never"])],
                          ["Independent managers", of(K["boutique"]["5"]["missed"], K["boutique"]["5"]["winners"]), of(K["boutique"]["5"]["right"], K["boutique"]["5"]["never"])]]),
         text=dict(x=0.6, y=5.15, w=12.0, paras=[
             "Branches fill a new fund faster, so few of these funds fall below €5m. The bar has to be set on our own launches.",
             "The data come from Spain and show what happened under past decisions. They don't show what a small fund could have become with more sales support."]),
         source=SOURCE),
    dict(title="Next step: replay the rule on our own launches before anybody uses it",
         table=dict(x=0.6, y=1.85, widths=[0.6, 6.4, 5.1], header=["", "Step", "Result"],
                    rows=[["1", "List every active launch of the last ten years with target, seed money and month-end assets", "One table, closed and merged funds included"],
                          ["2", "Replay the bar without seed money, by sales channel", "Later successes stopped and fund-years saved"],
                          ["3", "Raise the bar as far as it goes with no more than one later success stopped", "One bar per channel"],
                          ["4", "Test that bar on the most recent launches", "Go or no-go for the committee"]]),
         text=dict(x=0.6, y=5.15, w=12.0, paras=[
             "Pass mark I propose: on the most recent launches the bar stops no more than one later success and saves at least a quarter of the fund-years.",
             "If it fails, the reviews stay as they are."]),
         source="Independent student work by Julius Petersen, December 2026, built with Claude Code. Not connected to any fund company, no investment advice."),
]
