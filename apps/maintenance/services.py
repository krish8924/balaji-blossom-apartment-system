"""Flat-level ledger. Effective status derives from the current payment, not stale counters."""
import calendar
from datetime import date, datetime, timezone
from collections import defaultdict
from pymongo.errors import DuplicateKeyError, BulkWriteError
from apps.core.db import ready, today, now, display, displays
AMOUNT=800
DUE_DAY=11
def ym(d): return d.year,d.month
def first(d): return d.replace(day=1)
def months(start,end):
    y,m=start
    while (y,m)<=end:
        yield y,m
        y,m=(y+1,1) if m==12 else (y,m+1)
def due_date(year,month): return date(year,month,DUE_DAY).isoformat()
def label(year,month): return f"{calendar.month_name[month]} {year}"
def due_end(day):
    if day.day>=DUE_DAY: return ym(day)
    return (day.year-1,12) if day.month==1 else (day.year,day.month-1)
def sync_dues(db=None, as_of=None, user=None):
    db=db if db is not None else ready(); day=as_of or today()
    people=[user] if user else list(db.users.find({"role":"resident","active":True}))
    people=[p for p in people if p.get("active") and p.get("flat_no")]
    if not people:return
    existing={(d["flat_no"],d["year"],d["month"]) for d in db.maintenance_dues.find(
        {"flat_no":{"$in":[p["flat_no"] for p in people]}},{"flat_no":1,"year":1,"month":1})}
    missing=[]
    timestamp=now()
    for person in people:
        start=date.fromisoformat(person["maintenance_start"])
        for year,month in months(ym(start),due_end(day)):
            key=(person["flat_no"],year,month)
            if key in existing:continue
            existing.add(key)
            missing.append({"flat_no":person["flat_no"],"year":year,"month":month,"user_id":person["_id"],"wing":person["wing"],"amount":AMOUNT,"due_date":due_date(year,month),"created_at":timestamp})
    # Batch writes keep Atlas round trips bounded; concurrent sync may race only on the unique index.
    if missing:
        try:db.maintenance_dues.insert_many(missing,ordered=False)
        except BulkWriteError as exc:
            if exc.details.get("writeConcernErrors") or any(e.get("code")!=11000 for e in exc.details.get("writeErrors",[])):
                raise

def ensure_due(db,user,year,month):
    q={"flat_no":user["flat_no"],"year":year,"month":month}
    try:
        db.maintenance_dues.update_one(q,{"$setOnInsert":{**q,"user_id":user["_id"],"wing":user["wing"],"amount":AMOUNT,"due_date":due_date(year,month),"created_at":now()}},upsert=True)
    except DuplicateKeyError: pass
def ledger(db=None, as_of=None, flat_no=None, year=None, month=None, wing=None):
    db=db if db is not None else ready(); day=as_of or today()
    query={}
    for key,val in (("flat_no",flat_no),("year",year),("month",month),("wing",wing)):
        if val is not None and val!="": query[key]=val
    dues=list(db.maintenance_dues.find(query).sort([("year",-1),("month",-1),("flat_no",1)]))
    payments=list(db.payments.find(query).sort([("submitted_at",-1),("_id",-1)]))
    newest={}; active={}
    for p in payments:
        k=(p["flat_no"],p["year"],p["month"])
        newest.setdefault(k,p)
        if p.get("active_submission"): active.setdefault(k,p)
    result=[]
    for d in dues:
        k=(d["flat_no"],d["year"],d["month"])
        p=active.get(k) or newest.get(k)
        applicable=d["due_date"]<=day.isoformat()
        status=p["status"] if p else ("unpaid" if applicable else "not_due")
        result.append({**display(d),"period":label(d["year"],d["month"]),"status":status,"payment_date":p.get("payment_date") if p else None,"payment":display(p) if p else None,"applicable":applicable,"outstanding":d["amount"] if applicable and status!="verified" else 0})
    return result
def totals(rows):
    return {"verified":sum(r["amount"] for r in rows if r["status"]=="verified"),"pending":sum(r["amount"] for r in rows if r["status"]=="pending"),"outstanding":sum(r["outstanding"] for r in rows),"pending_count":sum(r["status"]=="pending" for r in rows),"verified_count":sum(r["status"]=="verified" for r in rows)}
def submit(db,user,data,as_of=None):
    day=as_of or today(); y,m=data["year"],data["month"]
    if not ym(date.fromisoformat(user["maintenance_start"])) <= (y,m) <= ym(day):
        raise ValueError("Choose a month from your maintenance start month through the current month.")
    ensure_due(db,user,y,m)
    p={"user_id":user["_id"],"resident_name":user["name"],"wing":user["wing"],"flat_no":user["flat_no"],"month":m,"year":y,"amount":AMOUNT,"payment_date":data["payment_date"].isoformat() if data.get("payment_date") else None,"transaction_reference":data.get("transaction_reference",""),"status":"pending","active_submission":True,"submitted_at":now(),"audit":[]}
    try: return db.payments.insert_one(p).inserted_id
    except DuplicateKeyError: raise ValueError("A pending or verified payment already exists for this flat and month.")
def review(db,payment,reviewer,action,note):
    if action not in ("verified","rejected"): raise ValueError("Invalid review action.")
    if action=="rejected" and not note.strip(): raise ValueError("A rejection reason is required.")
    when=now()
    audit={"action":action,"reviewer_id":reviewer["_id"],"reviewer_name":reviewer["name"],"at":when,"note":note}
    updated=db.payments.update_one({"_id":payment["_id"],"status":"pending"},{"$set":{"status":action,"active_submission":action=="verified","reviewed_at":when,"reviewed_by":reviewer["_id"],"reviewer_name":reviewer["name"],"review_note":note},"$push":{"audit":audit}})
    if not updated.modified_count: raise ValueError("This payment has already been reviewed.")
def payment_list(db,query):
    return [{**p,"period":label(p["year"],p["month"])} for p in displays(db.payments.find(query).sort([("payment_date",-1),("submitted_at",-1),("_id",-1)]))]
def filter_query(params,management=True):
    q={}
    for field,minimum,maximum in (("month",1,12),("year",2000,2100)):
        try:
            v=int(params.get(field,""))
            if minimum<=v<=maximum:q[field]=v
        except (ValueError,TypeError):pass
    if params.get("status") in ("pending","verified","rejected"):q["status"]=params["status"]
    if management:
        if params.get("wing") in ("A","B"):q["wing"]=params["wing"]
        flat=params.get("flat_no","")
        if flat and flat in [f"{w}-{n}" for w in "AB" for n in range(1, 25)]:q["flat_no"]=flat
    return q
def filter_context(request, db):
    return {"filters":request.GET,"months":list(enumerate(calendar.month_name))[1:],"years":range(today().year+1,1999,-1),"flats":list(db.flats.find().sort("flat_no",1))}
