import calendar
from django.shortcuts import render
from apps.core.auth import roles
from apps.core.db import ready,today,displays
from apps.maintenance.services import ledger,sync_dues,totals,payment_list,AMOUNT
@roles()
def dashboard(request):
    db=ready(); u=request.portal_user; day=today()
    news=displays(db.announcements.find({"date":{"$lte":day.isoformat()}}).sort("date",-1).limit(3))
    contacts=displays(db.contacts.find().sort("role",1).limit(5))
    if u["role"]=="resident":
        sync_dues(db,user=u); rows=ledger(db,flat_no=u["flat_no"])
        current=next((r for r in rows if (r["year"],r["month"])==(day.year,day.month)),None)
        return render(request,"dashboard/resident.html",{"summary":totals(rows),"current_status":current["status"] if current else "not_due","recent":payment_list(db,{"user_id":u["_id"]})[:5],"outstanding_rows":[r for r in rows if r["outstanding"]],"news":news,"contacts":contacts,"amount":AMOUNT,"today":day})
    sync_dues(db); rows=ledger(db); summary=totals(rows)
    residents=list(db.users.find({"role":"resident","active":True}))
    valid=list(db.payments.find({"status":"verified","reviewed_at":{"$exists":True}}))
    from django.utils import timezone
    current=[p for p in valid if timezone.localtime(p["reviewed_at"]).year==day.year]
    current_month=[p for p in current if timezone.localtime(p["reviewed_at"]).month==day.month]
    monthly=[sum(p["amount"] for p in current if timezone.localtime(p["reviewed_at"]).month==i) for i in range(1,13)]
    billed=[sum(r["amount"] for r in rows if r["year"]==day.year and r["month"]==i and r["status"]=="verified") for i in range(1,13)]
    due=[sum(r["outstanding"] for r in rows if r["year"]==day.year and r["month"]==i) for i in range(1,13)]
    charts={"labels":list(calendar.month_abbr)[1:],"collection":monthly,"verified":[sum(r["status"]=="verified" for r in rows),sum(r["status"]=="pending" for r in rows)],"occupancy":[sum(x["wing"]==w for x in residents) for w in "AB"],"billed":billed,"outstanding":due}
    stats={"flats":db.flats.count_documents({}),"registered":db.users.count_documents({"role":"resident"}),"occupied":len(residents),"vacant":db.flats.count_documents({})-len(residents),"pending":db.payments.count_documents({"status":"pending"}),"month_collection":sum(p["amount"] for p in current_month),"year_collection":sum(p["amount"] for p in current),"outstanding":summary["outstanding"]}
    return render(request,"dashboard/management.html",{"stats":stats,"charts":charts,"recent":payment_list(db,{"status":"pending"})[:8],"news":news,"today":day})
