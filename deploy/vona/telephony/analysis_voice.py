"""Offline operator statistics and transparent commercial sensitivity scenarios."""
import argparse
import json
import math
import statistics
from collections import Counter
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
        stages=[t for r in done for t in r.get("turns",[])]
        for name,stop,start in (("receive to decoded PCM","first_pcm_ms","first_audio_received_ms"),
                                ("first PCM to dispatch","dispatched_ms","first_pcm_ms"),
                                ("last active send to receive (raw)","first_audio_received_ms","last_active_sent_ms")):
            summary(path+" "+name,[t[stop]-t[start] for t in stages
                                   if t.get(stop) is not None and t.get(start) is not None])
        turns=[turn["from_last_active_input_ms"] for r in done for turn in r["responses"]]
        # Retain all events in the raw summary. A packet immediately before a
        # provider cancellation can be stale audio overlapping a new question.
        filtered=[t["from_last_active_input_ms"] for r in done for t in r["responses"]
                  if not t.get("overlap") and not any(0 <= i["at_ms"]-t["at_ms"] <= 500 for i in r["interruptions"])]
        summary(path+" raw packet proxy",turns)
        summary(path+" proxy excluding overlap and 500ms before flush",filtered)
        summary(path+" flush dispatch",[item["flush_dispatch_ms"] for r in done for item in r["interruptions"]])


def price_scenarios(u,fx):
    """Price unmatched tokens two ways. No claim that either is invoice-accurate."""
    prompt=u["promptTokenCount"]
    response=u["responseTokenCount"]
    thought=u["thoughtsTokenCount"]
    x=prompt-u["in_audio"]-u["in_text"]
    y=response-u["out_audio"]-u["out_text"]
    if (any(n for k,n in u.items() if k.endswith(("_video","_image","_document","_unknown")) or k.startswith("tool_"))
            or min(x,y)<0 or not u["totalTokenCount"] or u["cachedContentTokenCount"]
            or u["toolUsePromptTokenCount"] or prompt+response+thought!=u["totalTokenCount"]):
        return None
    known=u["in_text"]*.75+u["in_audio"]*3+u["out_audio"]*12+(u["out_text"]+thought)*4.5
    return x,y,(known+x*.75+y*4.5)*fx/1e6,(known+x*3+y*12)*fx/1e6


def session_counts(event):
    # Preserve the original ledger. Never silently combine unpriceable events.
    counts=Counter()
    seen=set()
    for row in event["usage"]:
        tokens=Counter(row["tokens"])
        identity=(row.get("turn_index"),tuple(sorted(tokens.items())))
        if row.get("possible_duplicate") or identity in seen or price_scenarios(tokens,1) is None:
            return None
        seen.add(identity)
        counts.update(tokens)
    return counts or None


def observed(fx,phone,infra):
    ledger=lab/"usage-3b3.jsonl"
    if not ledger.exists():
        return
    print("Usage events, summed per turn. Residual tokens priced as text vs audio. No invoice.")
    combined=Counter()
    groups={}
    duration=0
    complete=True
    def display(label,u,seconds):
        print(label,"seconds",round(seconds,3),dict(u))
        price=price_scenarios(u,fx)
        if not seconds or not price:
            print("Cost unknown")
            return False
        x,y,a,b=price
        print("Unattributed prompt/response",x,y,"THB/session or group",round(a,4),round(b,4))
        rates=[c*60/seconds for c in (a,b)]
        print("THB per connected min",*(round(r,4) for r in rates),
              "margin incl assumed phone and infra %",*(round(100*(4-r-phone-infra)/4,2) for r in rates))
        return True
    events=[json.loads(line) for line in ledger.read_text().splitlines() if line.strip()]
    reserved=Counter(r["id"] for r in events if r["kind"]=="reserve")
    ended=Counter(r["id"] for r in events if r["kind"]=="end")
    if reserved!=ended or any(n!=1 for n in ended.values()):
        print("Missing or repeated session record. Aggregate unknown.")
        complete=False
    for event in events:
        if event["kind"]!="end":
            continue
        counts=session_counts(event)
        if event.get("error") or event.get("outcome")=="cancelled":
            print("Incomplete session. Observed usage only.")
            complete=False
        if counts is None or ended[event["id"]]!=1:
            print("Missing, ambiguous or duplicate usage. Cost unknown.")
            complete=False
            continue
        seconds=event.get("connected_s",0)
        label=f'{event["path"]} {event.get("voice")} run={event.get("run")}'
        complete=display(label,counts,seconds) and complete
        totals=groups.setdefault(event["path"],[Counter(),0])
        totals[0].update(counts)
        totals[1]+=seconds
        combined.update(counts)
        duration+=seconds
    if complete and duration:
        for path,(counts,seconds) in groups.items():
            display("Combined "+path,counts,seconds)
        display("All observed",combined,duration)


def economics(fx,phone,infra):
    observed(fx,phone,infra)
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
