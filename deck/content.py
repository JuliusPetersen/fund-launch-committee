"""The five slides, with every figure taken from data/facts.json. build.py turns them into PowerPoint and PDF."""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
F = json.loads((ROOT / "data" / "facts.json").read_text())
K, HO = F["kinds"], F["holdout"]
SOURCE = "Source: CNMV fund files, January 2012 to August 2026, own calculation."
n = lambda v: f"{v:,}"
of = lambda a, b: f"{n(a)} of {n(b)}"
DT, LOW, ALL3, L5 = F["dates"], F["rules"]["one_low"], F["rules"]["year3_all"], F["one_low_late"]
B0 = F["bands"][0]

SLIDES = [
    dict(title="Proposal: a first review of every new active fund after one year",
         table=dict(x=0.6, y=1.85, widths=[2.5, 5.9], header=["Rule", "What we agree on"],
                    rows=[["When", "Twelve months after launch"], ["Bar", "5% of the target size as a starting point, so €5m for a target of €100m"],
                          ["Below the bar", "Back to the committee: new sales plan with a date, merger or closure"], ["Above the bar", "Stays in the regular product review"]]),
         text=dict(x=0.6, y=4.75, w=8.2, paras=[
             f"Why after one year: of {B0['n']} funds in Spain that held less than €5m by then, {B0['hits']} reached €100m within five years.",
             "Size opens the discussion. Margin, performance, client promises and the rest of the range decide it."]),
         side=dict(head="What we ask for today", paras=[
             "Agreement to replay this rule on our own launches from 2012 to 2021.",
             "No fund is closed on the basis of this paper."]),
         source="The bar should count client money only. The Spanish files don't mark seed money, so the replay behind this paper includes it."),
    dict(title="A fund below 5% of its target after one year almost never got there in time",
         chart=dict(x=0.6, y=1.75, w=7.7, h=4.9, label="Share of launches that reached €100m within five years, by assets after twelve months", unit="%",
                    cats=[(f"Below €{b['hi']}m" if b["lo"] == 0 else f"€{b['lo']}m to €{b['hi']}m") + f"  (n = {b['n']})" for b in F["bands"]],
                    vals=[round(100 * b["hits"] / b["n"], 1) for b in F["bands"]], strong=0),
         notes=[f"{n(LOW['open'])} launches were still below €100m after twelve months. {LOW['successes']} got there within five years, {F['floors']['5']['missed']} of them from below €5m.",
                f"Another {F['after_60']['low']} funds from below €5m got there later than that.",
                f"The real targets are not public, so €100m is assumed for all. At €200m the 5% bar stops {F['targets']['200']['missed']} of {F['targets']['200']['winners']} later successes."],
         source=SOURCE + f" {n(F['launches'])} active launches in Spain, closed funds included."),
    dict(title="A review after about one year saves the most fund-years",
         chart=dict(x=0.6, y=1.75, w=7.7, h=4.9, label="Fund-years saved by one review, if it may stop no more than one later success", unit="",
                    cats=[f"After {m} months, below €{d['bar']}m" for m, d in DT.items()], vals=[d["saved"] for d in DT.values()], strong=1),
         notes=[f"After six months no bar works. Some later successes still held only €{F['start_6']}m. Fifteen months looks slightly better than twelve, but not when the bar is set on older launches and tested on newer ones ({DT['12']['late_saved']} against {DT['15']['late_saved']}).",
                f"Closing every fund still short of the target after three years would save {ALL3['saved']} fund-years. The proposed €5m bar after one year saves {LOW['saved']}.",
                f"Two more reviews did not hold up. Three steps set on older launches stopped {F['steps_old']['late']['missed']} of {F['steps_old']['late']['successes']} later successes on newer ones."],
         source=SOURCE + f" Target €100m. One fund-year is one fund run for one more year, {n(LOW['spent'])} at stake after the first birthday. Assumes that stopped funds close at once."),
    dict(title="The one-year bar holds on newer funds but catches few weak funds at banks",
         table=dict(x=0.6, y=1.85, widths=[4.6, 3.0, 3.6], header=["Bar of €5m after one year", "Later successes stopped", "Stopped, not there in five years"],
                    rows=[["Launched 2012 to 2016", of(HO["early5"]["missed"], HO["early5"]["winners"]), of(HO["early5"]["right"], HO["early5"]["never"])],
                          ["Launched 2017 to 2021", of(HO["late5"]["missed"], HO["late5"]["winners"]), of(HO["late5"]["right"], HO["late5"]["never"])],
                          ["Banks and insurers", of(K["network"]["5"]["missed"], K["network"]["5"]["winners"]), of(K["network"]["5"]["right"], K["network"]["5"]["never"])],
                          ["Platforms for outside advisers", of(K["platform"]["5"]["missed"], K["platform"]["5"]["winners"]), of(K["platform"]["5"]["right"], K["platform"]["5"]["never"])],
                          ["Independent managers", of(K["boutique"]["5"]["missed"], K["boutique"]["5"]["winners"]), of(K["boutique"]["5"]["right"], K["boutique"]["5"]["never"])]]),
         text=dict(x=0.6, y=5.15, w=12.0, paras=[
             f"New funds of banks and insurers fill faster. At €10m the bar would catch {K['network']['10']['right']} of {K['network']['10']['never']} there, but stop {K['network']['10']['missed']} of {K['network']['10']['winners']} later successes. Our own bar has to come from our own launches.",
             "The data show what happened under past decisions. They don't show what a small fund could have become with more sales support."]),
         source=SOURCE),
    dict(title="Next step: replay the rule on our own launches before anybody uses it",
         table=dict(x=0.6, y=1.85, widths=[0.6, 6.4, 5.1], header=["", "Step", "Result"],
                    rows=[["1", "List every active launch from 2012 to 2021 with target, seed money and month-end assets", "One table, closed and merged funds included"],
                          ["2", "Set one bar for all channels on the launches up to 2016, without seed money", "Highest bar that stops no more than one later success"],
                          ["3", "Test this bar on the launches from 2017 to 2021", "Later successes stopped and fund-years saved"],
                          ["4", "Add margin, closure cost and net flows for every fund below the bar", "Money at stake, and funds that only fell with the market"]]),
         text=dict(x=0.6, y=5.15, w=12.0, paras=[
             "Pass mark I propose: on the launches from 2017 to 2021 the bar stops no more than one later success and saves at least a quarter of the fund-years.",
             f"The Spanish launches pass. The bar set on the older ones is €{DT['12']['old_bar']}m. On the newer ones it stops {of(DT['12']['late_missed'], L5['successes'])} and saves {of(DT['12']['late_saved'], L5['spent'])} fund-years. If ours fail, the reviews stay as they are."]),
         source="Independent student work by Julius Petersen, December 2026, built with Claude Code. Not connected to any fund company, no investment advice."),
]
