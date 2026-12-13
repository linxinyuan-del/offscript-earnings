from datetime import date, timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from offscript import new_call, rebuild
from dataset import ROOT, read, grade, parse_new, key, records
from ingest import describe, prepare
from model import training, forecast, backtest, transfer_test
from report import result, markdown
from research import compare
from speech import counts, tagged


class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events=cls.labels=None
        cls.txt=(ROOT/"sample.txt").read_text()
        cls.params=json.loads((ROOT/"sample.json").read_text())
        cls.real_format={**cls.params,"available_at":"2026-12-10T17:00:00-05:00"}
        del cls.real_format["illustrative"]

    def test_demo(self):
        with self.assertRaises(ValueError):
            new_call(self.params,self.txt,None,None,"own","scenario")
        p=new_call(self.params,self.txt,None,None,"fallback","scenario")
        self.assertEqual(p["sources"],{"AAPL":12,"MSFT":12,"META":12})
        self.assertAlmostEqual(p["scores"]["combined"],.6452,places=4)
        self.assertAlmostEqual(p["scores"]["financial"],.6512,places=4)
        self.assertIn("Experimental transfer",markdown(p))
        self.assertNotIn("realized",p)

    def test_frozen_cutoff(self):
        for d in ("2026-12-01","2026-12-02"):
            with self.assertRaises(ValueError):
                new_call(dict(self.params,day=d),self.txt,None,None,"fallback","scenario")

    def test_fitted_issuer(self):
        for ticker,n in [("AAPL",72),("MSFT",16),("META",16)]:
            raw=dict(self.params,ticker=ticker,period="FY2027Q2")
            p=new_call(raw,self.txt,None,None,"fallback","scenario")
            self.assertEqual(p["sources"],{ticker:n})
            self.assertEqual(p["training"],"issuer")
            self.assertTrue(0<p["scores"]["combined"]<1)

    def test_language_only(self):
        base={k:self.real_format[k] for k in ["ticker","period","day","available_at","complete","language","transcript_source"]}
        p=new_call(base,self.txt,self.events,self.labels,"fallback",language_only=True)
        self.assertNotIn("combined",p["scores"])
        self.assertAlmostEqual(p["scores"]["language"],.5097,places=4)
        self.assertNotIn("sales_b",p["evidence"])
        self.assertIn("Language only",markdown(p))

    def test_input_guards(self):
        for k,v in [("prior_eps",0),("low",52),("guide_checked",False),("gm",101),
                    ("available_at","2026-12-11T10:00:00-05:00"),("language","zh"),
                    ("available_at","2026-12-10T13:00"),("complete",False),("illustrative",True),
                    ("eps",float("nan")),("financial_source","file:///tmp/test"),("delta",30)]:
            with self.subTest(field=k), self.assertRaises(ValueError):
                new_call({**self.real_format,k:v},self.txt,self.events,self.labels,"fallback")
        event,_=parse_new({**self.real_format,"low":None,"high":None},self.txt)
        self.assertEqual(event["x"]["missing"],1)
        self.assertEqual(event["x"]["gap"],0)

    def test_speaker_checks(self):
        with self.assertRaises(ValueError):parse_new(self.real_format,"[prepared] CEO: Hello.")
        with self.assertRaises(ValueError):parse_new(self.real_format,"[answer] CFO: Hi\n"+self.txt)
        with self.assertRaises(ValueError):parse_new(self.real_format,"[other] A: Hi\n"+self.txt)
        d=describe("[prepared] D: Growth was strong.")
        self.assertIn("analyst",d["absent"])
        self.assertNotIn("scores",d)

    def test_negation_scope(self):
        c=counts("Not strong, but strong. Never strong.")
        self.assertEqual(c["negated"],2)
        self.assertEqual(c["positive"],1)

    def test_roster(self):
        roster={"Leader":"management","Pat":"analyst","Host":"operator"}
        raw="Leader: Sales were strong.\nHost: Questions?\nPat: How about costs?\nLeader: Flat."
        self.assertIn("[answer] Leader: Flat.",prepare(raw,roster))
        with self.assertRaises(ValueError): prepare(raw,{"Leader":"management"})

    def test_horizon(self):
        start=date(2024,1,2)
        dates=[start+timedelta(days=i) for i in range(40) if (start+timedelta(days=i)).weekday()<5]
        b=[dict(date=d.isoformat(),close=100) for d in dates]
        a=[dict(r) for r in b]
        a[0]["close"]=999
        a[1]["close"]=200
        a[21]["close"]=220
        g=grade(start.isoformat(),a,b)
        self.assertAlmostEqual(g["delta"],10)
        self.assertEqual(g["end"],dates[21].isoformat())
        self.assertFalse(grade(start.isoformat(),b,b)["won"])
        with self.assertRaises(ValueError): grade(start.isoformat(),a[:21],b)
        with self.assertRaises(ValueError): grade(start.isoformat(),a,b[:3]+b[4:])

    def test_build_custom_history(self):
        with TemporaryDirectory() as tmp:
            manifest=Path(tmp)/"input.json"
            folder=Path(tmp)/"dataset"
            items=[]
            for i in range(13):
                d=date(2019+i//4,1+3*(i%4),12)
                items.append(dict(self.real_format,ticker="ABC",period=f"FY{d.year}Q{i%4+1}",
                    day=d.isoformat(),available_at=f"{d}T16:00:00-05:00",turns=tagged(self.txt),
                    outcome=dict(entry=str(d+timedelta(days=1)),end=str(d+timedelta(days=31)),delta=1-2*(i%2))))
            manifest.write_text(json.dumps(items))
            rebuild(manifest,folder)
            events,labels=read(folder)
            r=backtest(events,labels)
            self.assertEqual(len(r),1)
            self.assertEqual(r[0]["sources"],{"ABC":12})
            self.assertNotIn("subscription",(folder/"speech.csv").read_text())

    def test_latest_outcome_excluded(self):
        events=[]
        labels={}
        for ticker in ("AAA","BBB","CCC"):
            for i in range(14):
                d=date(2019+i//4,1+3*(i%4),12)
                row=dict(self.params,ticker=ticker,day=str(d),period=f"FY{d.year}Q{i%4+1}",eps=2+i/20)
                e,_=parse_new(row,self.txt,scenario=True)
                events.append(e)
                labels[key(e)]={"entry":str(d+timedelta(days=1)),"end":str(d+timedelta(days=31)),"delta":1-2*(i%2)}
        target=events[-1]
        baseline=forecast(events,labels,target)
        labels[key(target)]["delta"] *= -1
        self.assertEqual(baseline,forecast(events,labels,target))
        labels[key(events[-2])]["end"]=target["day"]
        self.assertEqual(forecast(events,labels,target)["n"],12)
        trans=forecast(events,labels,target,"transfer")
        self.assertEqual(trans["sources"],{"AAA":12,"BBB":12})
        for e in events:
            if e["ticker"]=="CCC":
                labels[key(e)]["delta"] *= -1
        self.assertEqual(trans,forecast(events,labels,target,"transfer"))

if __name__=="__main__":
    unittest.main()
