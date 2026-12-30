from django.shortcuts import render
from apps.core.auth import management
from apps.core.db import ready,display,today
from apps.maintenance.services import sync_dues,ledger
@management
def layout(request):
    db=ready();sync_dues(db);people={u["flat_no"]:display(u) for u in db.users.find({"role":"resident","active":True})}
    day=today();curr={r["flat_no"]:r["status"] for r in ledger(db,year=day.year,month=day.month)}
    wings=[]
    for wing in "AB":
        floors=[]
        for floor in range(4,0,-1):
            flats=[]
            for f in db.flats.find({"wing":wing,"floor":floor}).sort("flat_no",1):
                flats.append({**f,"owner":people.get(f["flat_no"]),"status":curr.get(f["flat_no"],"not_due")})
            floors.append({"number":floor,"flats":flats})
        wings.append({"name":wing,"floors":floors,"occupied":sum(u["wing"]==wing for u in people.values())})
    return render(request,"apartment/layout.html",{"wings":wings,"occupied":len(people)})
