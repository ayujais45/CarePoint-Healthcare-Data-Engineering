"""Creates the synthetic CarePoint data set. Fixed seed, so every run gives the same files."""
import pandas as pd, numpy as np, random, os
from datetime import datetime, timedelta as td
random.seed(42); R=random
os.makedirs("data/raw",exist_ok=True); os.makedirs("data/incremental",exist_ok=True); os.makedirs("data/answer_key",exist_ok=True)
log=[]
def note(f,cond,n): log.append((f,cond,n))
def fmt(t):   # deliberately mixed date-time formats
    if t is None: return ""
    return t.strftime(R.choices(["%Y-%m-%d %H:%M:%S","%d/%m/%Y %H:%M","%Y-%m-%dT%H:%M:%S"],[85,8,7])[0])
def dfmt(d): return d.strftime(R.choices(["%Y-%m-%d","%d/%m/%Y"],[90,10])[0]) if d else ""
def var(s): return R.choices([s,s.title(),s.lower(),s+" "],[85,5,5,5])[0]
def at(start,days): return start+td(days=R.randrange(days),hours=R.randrange(8,18),minutes=R.choice(range(0,60,5)))
def save(name,rows,folder="raw"): pd.DataFrame(rows).to_csv(f"data/{folder}/{name}.csv",index=False)

# departments and doctors
names=["General Medicine","Cardiology","Orthopaedics","Paediatrics","ENT","Dermatology","Emergency","Gynaecology","Old Wellness Unit","Neurology"]
depts=[dict(department_id=f"D{i:02d}",department_name=n,department_type="EMERGENCY" if n=="Emergency" else "CLINICAL",
            active_flag="N" if i==9 else "Y") for i,n in enumerate(names,1)]
active=[d["department_id"] for d in depts if d["active_flag"]=="Y"]
doctors=[dict(doctor_id=f"DOC{i:03d}",department_id=active[i%len(active)]) for i in range(1,64)]
save("department_master",depts); save("doctor_master",doctors)

# patients
SYS=["HIS_OPD","HIS_IPD","HIS_ER"]
def person(pid):
    return dict(patient_id=pid,source_system=R.choices(SYS,[70,18,12])[0],name_token=f"NT_{R.randrange(1500):04d}",
        dob=datetime(1940,1,1)+td(days=R.randrange(30000)),gender_code=R.choice("MF"),phone_token=f"PH_{R.getrandbits(40):010x}",
        city=R.choice(["Kurnool","Nandyal","Adoni","Hyderabad","Anantapur"]),registration_date=datetime(2024,1,1)+td(days=R.randrange(700)))
base=[person(f"P{i:06d}") for i in range(1,5001)]
for p in base: p["truth"]=p["patient_id"]; p["updated_at"]=p["registration_date"]+td(days=R.randrange(30),hours=10)
extra=[]; nxt=5001
for p in R.sample(base[:4000],150):       # same person registered again: should auto-match
    q=dict(p,patient_id=f"P{nxt:06d}",source_system=R.choice(SYS),name_token=p["name_token"].lower()+" "); nxt+=1; extra.append(q)
for i,p in enumerate(R.sample(base[:4000],60)):   # uncertain: must stay unresolved
    q=dict(p,patient_id=f"P{nxt:06d}",truth=f"P{nxt:06d}"); nxt+=1
    if i%2: q["phone_token"]=f"PH_{R.getrandbits(40):010x}"
    else: q["dob"]=p["dob"]+td(days=365)
    extra.append(q)
for p in R.sample(base[4000:4500],25):    # incident 13: same ID, other system, other person
    q=person(p["patient_id"]); q["source_system"]=R.choice([s for s in SYS if s!=p["source_system"]])
    q["truth"]=p["patient_id"]+"_B"; q["updated_at"]=q["registration_date"]; extra.append(q)
newer=[dict(p,city="Guntur",updated_at=p["updated_at"]+td(days=60)) for p in R.sample(base[4500:],80)]
exact=[dict(p) for p in R.sample(base,100)]
rows=base+extra+newer+exact; R.shuffle(rows)
out=[]; truth={}
for p in rows:
    truth[(p["source_system"],p["patient_id"])]=p["truth"]
    o={k:v for k,v in p.items() if k!="truth"}
    o["gender_code"]=R.choices([p["gender_code"],p["gender_code"].lower(),{"M":"Male","F":"Female"}[p["gender_code"]]],[90,5,5])[0]
    o["dob"]=dfmt(p["dob"]); o["registration_date"]=dfmt(p["registration_date"]); o["updated_at"]=fmt(p["updated_at"])
    out.append(o)
for o in R.sample(out,120): o[R.choice(["city","phone_token","dob"])]=""
save("patient_master",out)
pd.DataFrame([(s,i,t) for (s,i),t in truth.items()],columns=["source_system","patient_id","true_person"]).to_csv("data/answer_key/patient_identity_truth.csv",index=False)
for c,n in [("re-registration of same person",150),("uncertain match",60),("patient ID collision",25),("newer version of record",80),("exact duplicate row",100),("blank city, phone or dob",120)]: note("patient_master",c,n)

# appointments
people=base
appts=[]
for i in range(1,8301):
    p=R.choice(people); doc=R.choice(doctors)
    st=R.choices(["COMPLETED","CANCELLED","NO_SHOW","BOOKED"],[78,9,8,5])[0]
    appts.append(dict(appointment_id=f"A{i:06d}",patient_id=p["patient_id"],department_id=doc["department_id"],doctor_id=doc["doctor_id"],
        t=at(datetime(2026,1,1),181),status=st,source_system=p["source_system"]))
bad=R.sample(appts,140)
for a in bad[:80]: a["patient_id"]=f"P9{R.randrange(10**5):05d}"
for a in bad[80:110]: a["department_id"]="D99"
for a in bad[110:]: a["department_id"]="D09"
dupb=[dict(a,appointment_id=f"A{8300+i:06d}",status="BOOKED") for i,a in enumerate(R.sample([a for a in appts if a not in bad],100),1)]
allA=appts+dupb+[dict(a) for a in R.sample(appts,60)]; R.shuffle(allA)
def arow(a): return dict(appointment_id=a["appointment_id"],patient_id=a["patient_id"],department_id=a["department_id"],doctor_id=a["doctor_id"],
    appointment_datetime=fmt(a["t"]),status=var(a["status"]),source_system=a["source_system"])
save("appointments",[arow(a) for a in allA])
for c,n in [("unknown patient",80),("unknown department D99",30),("inactive department D09",30),("duplicate booking",100),("exact duplicate row",60)]: note("appointments",c,n)

# visits
badids={a["appointment_id"] for a in bad}
src=[a for a in appts if a["status"]=="COMPLETED" and a["appointment_id"] not in badids]
visits=[]
def mkvisit(n,aid,pid,dep,t):
    ci=t+td(minutes=R.randrange(-15,10)); cs=ci+td(minutes=R.randrange(5,75)); ce=cs+td(minutes=R.randrange(5,40))
    return dict(visit_id=f"V{n:06d}",appointment_id=aid,patient_id=pid,department_id=dep,ci=ci,cs=cs,ce=ce,visit_status="COMPLETED")
for a in src: visits.append(mkvisit(len(visits)+1,a["appointment_id"],a["patient_id"],a["department_id"],a["t"]))
for i in range(350):
    p=R.choice(people); visits.append(mkvisit(len(visits)+1,"",p["patient_id"],"D07",at(datetime(2026,1,1),181)))
s=R.sample(range(len(src)),130)
for i in s[:60]: visits[i]["appointment_id"]=f"A9{R.randrange(10**5):05d}"
for i in s[60:]: visits[i]["ce"]=visits[i]["cs"]-td(minutes=20)
save("visits",[dict(visit_id=v["visit_id"],appointment_id=v["appointment_id"],patient_id=v["patient_id"],department_id=v["department_id"],
    checkin_time=fmt(v["ci"]),consultation_start=fmt(v["cs"]),consultation_end=fmt(v["ce"]),visit_status=var(v["visit_status"])) for v in visits])
note("visits","walk-in without appointment (valid)",350); note("visits","appointment reference not found",60); note("visits","consultation end before start",70)

# laboratory
labs=[]; late=[]
for i in range(1,5001):
    v=R.choice(visits); o=v["cs"]+td(minutes=10); c=o+td(minutes=R.randrange(10,90)); r=c+td(hours=R.randrange(1,20))
    labs.append(dict(lab_order_id=f"L{i:06d}",visit_id=v["visit_id"],test_code=R.choice(["CBC","LFT","KFT","LIPID","XRAY","HBA1C"]),o=o,c=c,r=r,lab_status="COMPLETED"))
s=R.sample(labs,480)
for l in s[:50]: l["visit_id"]=""
for l in s[50:250]: l["r"]=l["c"]+td(hours=R.randrange(30,96))
for l in s[250:280]: l["r"]=l["c"]-td(hours=2)
for l in s[280:]: l["r"]=None; l["lab_status"]="PENDING"; late.append(l)
def lrow(l): return dict(lab_order_id=l["lab_order_id"],visit_id=l["visit_id"],test_code=l["test_code"],ordered_at=fmt(l["o"]),
    sample_collected_at=fmt(l["c"]),result_ready_at=fmt(l["r"]),lab_status=var(l["lab_status"]))
save("lab_orders",[lrow(l) for l in labs])
for c,n in [("missing visit link",50),("late result over 24 h",200),("result before sample",30),("pending result",200)]: note("lab_orders",c,n)

# prescriptions and dispensing
MED=[f"MED{i:03d}" for i in range(1,41)]
rx=[dict(prescription_id=f"RX{i:06d}",visit_id=(v:=R.choice(visits))["visit_id"],medicine_code=R.choice(MED),prescribed_quantity=R.randrange(5,31),
    t=v["cs"]+td(minutes=15),prescription_status="ACTIVE") for i in range(1,5501)]
badq=R.sample(rx,60)
for x in badq: x["prescribed_quantity"]=R.choice([0,-5,""])
def prow(x): return dict(prescription_id=x["prescription_id"],visit_id=x["visit_id"],medicine_code=x["medicine_code"],
    prescribed_quantity=x["prescribed_quantity"],prescribed_at=fmt(x["t"]),prescription_status=var(x["prescription_status"]))
save("prescriptions",[prow(x) for x in rx+R.sample([x for x in rx if x not in badq],80)])
note("prescriptions","zero, negative or blank quantity",60); note("prescriptions","duplicate row",80)
good=[x for x in rx if x not in badq]; sel=R.sample(good,5100)
disp=[]
for i,x in enumerate(sel):
    q=x["prescribed_quantity"]; st="DISPENSED"
    if i<300: q=max(1,q//2); st="PARTIAL"
    elif i<400: q=q+R.randrange(1,6)
    disp.append(dict(dispense_id=f"DS{i+1:06d}",prescription_id=x["prescription_id"],medicine_code=x["medicine_code"],
        dispensed_quantity=q,dispensed_at=fmt(x["t"]+td(minutes=R.randrange(10,180))),dispense_status=var(st)))
for d in disp[400:450]: d["medicine_code"]=R.choice([m for m in MED if m!=d["medicine_code"]])
for d in disp[450:510]: d["prescription_id"]=f"RX9{R.randrange(10**5):05d}"
R.shuffle(disp); save("pharmacy_dispensing",disp)
for c,n in [("partial dispensing",300),("excess dispensing",100),("medicine code mismatch",50),("missing prescription",60)]: note("pharmacy_dispensing",c,n)

# bills
bills=[]
for i,v in enumerate(R.sample(visits,5600),1):
    c,l,p=R.choice([300,500,700]),R.choice([0,250,600,900]),R.randrange(0,1500,50); d=R.choice([0,0,0,50,100])
    bills.append(dict(bill_id=f"B{i:06d}",visit_id=v["visit_id"],t=v["ce"]+td(hours=1),consultation_charge=c,lab_charge=l,pharmacy_charge=p,discount=d,net_amount=c+l+p-d,bill_status="FINAL"))
s=R.sample(bills,210)
for b in s[:100]: b["net_amount"]+=R.choice([-100,50,200])
def brow(b): return dict(bill_id=b["bill_id"],visit_id=b["visit_id"],bill_date=fmt(b["t"]),**{k:b[k] for k in ["consultation_charge","lab_charge","pharmacy_charge","discount","net_amount"]},bill_status=var(b["bill_status"]))
corr=[dict(b,t=b["t"]+td(days=2),lab_charge=b["lab_charge"]+100,net_amount=b["net_amount"]+100,bill_status="CORRECTED") for b in s[100:150]]
save("bills",[brow(b) for b in bills+corr+s[150:]])
for c,n in [("net amount does not add up",100),("corrected bill version",50),("duplicate bill row",60)]: note("bills",c,n)

# payments
pays=[]
def pay(bid,t,amt,st="SUCCESS"):
    n=len(pays)+1; pays.append(dict(payment_id=f"PY{n:06d}",bill_id=bid,payment_datetime=fmt(t),amount=amt,
        payment_mode=R.choice(["CASH","UPI","CARD","INSURANCE"]),payment_status=var(st),transaction_reference=f"TXN{n:08d}"))
for i,b in enumerate(R.sample(bills,5300)):
    amt=b["net_amount"]; t=b["t"]+td(minutes=R.randrange(5,600))
    if i<400: pay(b["bill_id"],t,round(amt*0.5,2))
    elif i<600: pay(b["bill_id"],t,amt,"FAILED")
    elif i<660: pay(b["bill_id"],t,amt+100)
    else: pay(b["bill_id"],t,amt)
for i in range(60): pay(f"B9{R.randrange(10**5):05d}",at(datetime(2026,3,1),90),500)
for p in R.sample(pays[700:5200],15): p["amount"]=-abs(p["amount"])
dups=[dict(p) for p in R.sample(pays[700:5200],100)]
save("payments",pays+dups)
for c,n in [("partial payment",400),("failed payment",200),("overpayment",60),("orphan payment",60),("negative amount",15),("duplicate payment",100)]: note("payments",c,n)

# admissions
adm=[]
for i,v in enumerate(R.sample(visits,900),1):
    a=v["ce"]+td(hours=1); d=a+td(days=R.randrange(1,10),hours=R.randrange(8))
    adm.append(dict(admission_id=f"AD{i:05d}",patient_id=v["patient_id"],visit_id=v["visit_id"],ward_id=f"W{R.randrange(1,9):02d}",a=a,d=d,discharge_status="DISCHARGED"))
s=R.sample(adm,135)
for x in s[:30]: x["visit_id"]=""
for x in s[30:55]: x["d"]=x["a"]-td(days=1)
for x in s[55:]: x["d"]=None; x["discharge_status"]="ADMITTED"
save("admissions_discharge",[dict(admission_id=x["admission_id"],patient_id=x["patient_id"],visit_id=x["visit_id"],ward_id=x["ward_id"],
    admitted_at=fmt(x["a"]),discharged_at=fmt(x["d"]),discharge_status=var(x["discharge_status"])) for x in adm])
for c,n in [("missing visit",30),("discharge before admission",25),("missing discharge time",80)]: note("admissions_discharge",c,n)

# incremental and incident files (Missions D and F)
for l in late[:100]: l["r"]=datetime(2026,7,2,9,0); l["lab_status"]="COMPLETED"
save("lab_orders_late_batch",[lrow(l) for l in late[:100]],"incremental")
save("payments_redelivered_batch",pays[:500],"incremental")
save("bills_correction_batch",[brow(dict(b,t=datetime(2026,7,2,10,0),discount=b["discount"]+50,net_amount=b["net_amount"]-50,bill_status="CORRECTED")) for b in bills[:40]],"incremental")
save("bills_broken_batch",[brow(b) for b in bills[:20]]+[dict(brow(bills[20]),net_amount="ERROR")],"incremental")
newA=[dict(appointment_id=f"A{9000+i:06d}",patient_id=R.choice(people)["patient_id"],department_id=R.choice(active),doctor_id=f"DOC{R.randrange(1,64):03d}",t=at(datetime(2026,7,1),5),status="BOOKED",source_system="HIS_OPD") for i in range(200)]
for a in newA:
    a["department_id"]=next(d["department_id"] for d in doctors if d["doctor_id"]==a["doctor_id"])
    a["source_system"]=next(p["source_system"] for p in people if p["patient_id"]==a["patient_id"])
save("appointments_incremental",[arow(a) for a in newA],"incremental")
save("patient_updates_batch",[dict(o,city="Vijayawada",updated_at="2026-07-02 08:00:00") for o in R.sample([o for o in out if o["phone_token"] and o["dob"]],50)],"incremental")
pd.DataFrame(log,columns=["file","injected_condition","count"]).to_csv("data/answer_key/injected_issues.csv",index=False)
