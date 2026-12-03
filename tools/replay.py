"""Deterministic host replay with an independent contract oracle."""
from argparse import ArgumentParser
from itertools import groupby
import json
from pathlib import Path
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[1]
SCENARIOS=("recorded","isolated","missing","stale","range")
MODES={"fixed","late-fault"}


def scenario(data, name):
    if name not in SCENARIOS:
        raise ValueError("unsupported scenario")
    raw = data["rows"] if name=="recorded" else next(
        list(records) for ok, records in groupby(data["rows"],lambda row: row[1] is not None) if ok
    )[:12]
    rows=[]
    for i, (source_hour, temperature) in enumerate(raw,1):
        status=0 if temperature is not None else 1
        value=temperature if temperature is not None else 0
        if name=="isolated" and i==2: status=1
        if i<=3 and name in ("missing","stale","range"):
            status={"missing":1,"stale":2,"range":0}[name]
            if name=="range": value=610
        rows.append({"tick_ms":i*1000,"temperature":value,"status":status,"source_hour":source_hour,"original":temperature})
    return rows


def oracle(rows):
    fault_streak=good_streak=0
    degraded=False
    for row in rows:
        good=row["status"] == 0 and -600 <= row["temperature"] <= 600
        fault_streak = 0 if good else fault_streak+1
        good_streak = good_streak+1 if good else 0
        if fault_streak >= 3: degraded=True
        elif good_streak >= 2: degraded=False
        yield degraded


def replay(rows, mode):
    if mode not in MODES or not 1 <= len(rows) <= 4096:
        raise ValueError("mode or size outside replay contract")
    last=0
    for row in rows:
        tick,status,temp = (row[k] for k in ("tick_ms","status","temperature"))
        if any(type(x) is not int for x in (tick,status,temp)) or not last<tick<=4100000 or not 0<=status<=3 or not -32768<=temp<=32767:
            raise ValueError("row outside replay contract")
        last=tick
    raw="".join(f"{r['tick_ms']} {r['status']} {r['temperature']}\n" for r in rows)
    p=subprocess.run([ROOT/"build/hardwarebridge",mode],input=raw,capture_output=True,text=True,check=True,timeout=10)
    observations=[json.loads(line) for line in p.stdout.splitlines()]
    if len(observations) != len(rows):
        raise ValueError("C output count did not match input")
    trace=[{**source,**actual,"expected_degraded":expected} for source,actual,expected in zip(rows,observations,oracle(rows))]
    first=next((row["tick_ms"] for row in trace if row["degraded"] != row["expected_degraded"]),None)
    return {"first_violation_ms":first,"observations":trace}


def main():
    cli=ArgumentParser()
    cli.add_argument("--scenario",choices=SCENARIOS,default="missing")
    cli.add_argument("--build",choices=sorted(MODES),default="fixed")
    cli.add_argument("--web-output",type=Path)
    args=cli.parse_args()
    data=json.loads((ROOT/"data/temperature.json").read_text())
    if args.web_output:
        out=args.web_output
        out.mkdir(exist_ok=True,parents=True)
        summary={}
        for name in SCENARIOS:
            for mode in sorted(MODES):
                key=f"{name}-{mode}"
                test=replay(scenario(data,name),mode)
                summary[key]={"count":len(test["observations"]),"first_violation_ms":test["first_violation_ms"],
                              "first":test["observations"][:12]}
                with (out/f"{key}.jsonl").open("w") as stream:
                    for line in test["observations"]:
                        stream.write(json.dumps(line,separators=(",",":"))+"\n")
        for local in (ROOT/"web").iterdir():
            shutil.copyfile(local,out/local.name)
        (out/"reports.json").write_text(json.dumps(summary,separators=(",",":")))
    else:
        result=replay(scenario(data,args.scenario),args.build)
        print(json.dumps({"first_violation_ms":result["first_violation_ms"]},separators=(",",":")))
        for row in result["observations"]:
            print(json.dumps(row,separators=(",",":")))


if __name__=="__main__":
    main()
