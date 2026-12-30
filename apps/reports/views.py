import csv,calendar
from django.shortcuts import render
from django.http import HttpResponse
from apps.core.auth import management
from apps.core.db import ready,today
from apps.maintenance.services import *
@management
def reports(request):
    db=ready();sync_dues(db)
    q=filter_query(request.GET)
    rows=ledger(db,flat_no=q.get("flat_no"),year=q.get("year"),month=q.get("month"),wing=q.get("wing"))
    if q.get("status"):rows=[r for r in rows if r["status"]==q["status"]]
    if request.GET.get("outstanding")=="1":rows=[r for r in rows if r["outstanding"]]
    payments=payment_list(db,q)
    if request.GET.get("outstanding")=="1":
        keys={(r["flat_no"],r["year"],r["month"]) for r in rows}
        payments=[p for p in payments if (p["flat_no"],p["year"],p["month"]) in keys]
    if request.GET.get("export") in ("ledger","payments"):
        response=HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"]='attachment; filename="balaji-maintenance-report.csv"'
        response.write("\ufeff");writer=csv.writer(response)
        def safe(val):
            return "'"+val if isinstance(val,str) and val.startswith(("=","+","-","@","\t","\r")) else val
        if request.GET["export"]=="payments":
            writer.writerow(["Flat","Resident","Month","Year","Amount INR","Payment date","Status","Reviewer","Review note"])
            for p in payments:writer.writerow([safe(v) for v in [p["flat_no"],p["resident_name"],p["month"],p["year"],p["amount"],p.get("payment_date"),p["status"],p.get("reviewer_name"),p.get("review_note")]])
        else:
            writer.writerow(["Wing","Flat","Month","Year","Amount INR","Status","Outstanding INR"])
            for r in rows:writer.writerow([r[k] for k in ("wing","flat_no","month","year","amount","status","outstanding")])
        return response
    grouped={}
    for r in rows:
        k=(r["year"],r["month"],r["wing"])
        val=grouped.setdefault(k,{"period":r["period"],"wing":r["wing"],"verified":0,"pending":0,"outstanding":0})
        if r["status"] in ("verified","pending"):val[r["status"]]+=r["amount"]
        val["outstanding"]+=r["outstanding"]
    return render(request,"reports/index.html",{"summary":totals(rows),"rows":rows,"payments":payments,"groups":list(grouped.values()),**filter_context(request,db)})
