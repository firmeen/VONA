"""Offline operator statistics and transparent commercial sensitivity scenarios."""
import argparse
import json
import math
import statistics
from pathlib import Path

lab=Path(__file__).resolve().parents[4]/"Dograh-Local/telephony"


def summary(name,items):
    if not items:
        print(name,"NOT TESTED")
        return
    seq=sorted(items)
    p=lambda value:seq[math.ceil(value*len(seq))-1]
    values=[min(seq),statistics.mean(seq),statistics.median(seq),p(.9),p(.95),p(.99),max(seq)]
    print(name,len(seq),*(round(x,2) for x in values))


def latency():
    print("metric n min mean P50 P90 P95 P99 max (ms)")
    for file in ["sample.jsonl","sample-final.txt","sample-3b3.txt"]:
        if not (lab/file).exists():
            continue
        rows=[json.loads(x) for x in (lab/file).read_text(encoding="utf-8-sig").splitlines()
              if x.startswith('{"test": "2000"')]
        for name in ("setup_ms","first_rtp_ms","signal_ms"):
            summary(file+" "+name,[r[name] for r in rows if r.get(name) is not None])
        print("RTP gap count",sum(r["gaps"] for r in rows))
    events=[json.loads(x) for x in (lab/"usage-3b3.jsonl").read_text().splitlines()]
    for path in ["direct","sip"]:
        done=[r for r in events if r["kind"]=="end" and r["path"]==path]
        for key in ("connect_ms","ready_ms","first_input_ms","first_generated_ms","first_dispatched_ms"):
            summary(path+" "+key,[r[key] for r in done if key in r])
        summary(path+" turn proxy",[turn["from_last_active_input_ms"] for r in done for turn in r["responses"]])
        summary(path+" flush dispatch",[item["flush_dispatch_ms"] for r in done for item in r["interruptions"]])


def economics(fx,phone,infra):
    # Google published per-minute approximations, no prior-turn rebilling here.
    ai=fx*(.005+.018*.4+1000*.75/1e6+100*4.5/1e6)
    unit=ai+phone+infra
    print("Planning THB only. No carrier quote, no tax or overhead.")
    print("minutes revenue AI total-cost profit margin% AI-ceiling non-AI-ceiling")
    for m in [1,5,10,20,100,1000,10000,100000]:
        print(m,*(round(v,4) for v in (m*4,m*ai,m*unit,m*(4-unit),100*(4-unit)/4,
                                        m*(1.6-infra-phone),m*(1.6-ai))))
    # One turn every 20s. All earlier audio retained and repriced at input rates.
    for m in [1,5,10,20]:
        turns=m*3
        history_audio=(.005+.4*.018*3/12)/3
        print("Uncached audio stress",m,"min THB/min",
              round(ai+fx*history_audio*(turns-1)/2,4))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=["latency","cost"])
    parser.add_argument("--fx",type=float,default=34.0)
    parser.add_argument("--phone",type=float,default=.75)
    parser.add_argument("--infra",type=float,default=.20)
    args=parser.parse_args()
    if args.action=="latency":
        latency()
    else:
        economics(args.fx,args.phone,args.infra)
