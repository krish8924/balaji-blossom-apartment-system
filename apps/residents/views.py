from django.shortcuts import render, redirect
from django.contrib import messages
from django.views.decorators.http import require_POST,require_http_methods
from pymongo.errors import DuplicateKeyError
from apps.core.auth import management,roles
from apps.core.db import ready,doc,display,displays,now,today
from apps.core.forms import ResidentForm,StaffForm
from apps.maintenance.services import payment_list,sync_dues
import re
@management
def residents(request):
    db=ready(); q={"role":"resident"}
    search=request.GET.get("q","").strip()[:100]
    if search: q["$or"]=[{"name":{"$regex":re.escape(search),"$options":"i"}},{"phone":{"$regex":re.escape(search)}}]
    if request.GET.get("wing") in ("A","B"):q["wing"]=request.GET["wing"]
    if request.GET.get("floor") in ("1","2","3","4"):q["floor"]=int(request.GET["floor"])
    if request.GET.get("flat_no"):q["flat_no"]=request.GET["flat_no"][:10]
    return render(request,"residents/list.html",{"items":displays(db.users.find(q).sort("flat_no",1)),"filters":request.GET,"flats":list(db.flats.find().sort("flat_no",1))})
@roles("admin")
@require_http_methods(["GET","POST"])
def resident_form(request,ident=None):
    db=ready(); item=doc(db.users,ident) if ident else None
    if item and item["role"]!="resident":return redirect("residents")
    form=ResidentForm(request.POST or None,initial=item or {"maintenance_start":today().replace(day=1)})
    # Liability and flat identity cannot be rewritten after a ledger exists.
    if request.method=="POST" and form.is_valid():
        d=form.cleaned_data.copy(); d["maintenance_start"]=d["maintenance_start"].isoformat()
        d.update(
            wing=d["flat_no"][0],
            floor=(int(d["flat_no"].split("-")[1]) - 1) // 6 + 1,
            updated_at=now())
        if item and (d["flat_no"]!=item["flat_no"] or d["maintenance_start"]!=item["maintenance_start"]):
            form.add_error(None,"Flat and liability start cannot be changed on an existing account. Deactivate it and register a new owner account instead.")
        else:
            try:
                if item:
                    update={"$set":d}
                    if d["phone"]!=item["phone"]:update["$inc"]={"session_version":1}
                    db.users.update_one({"_id":item["_id"]},update)
                else:
                    db.users.insert_one({**d,"role":"resident","active":True,"created_at":now(),"session_version":0})
                messages.success(request,"Resident saved.");return redirect("residents")
            except DuplicateKeyError:form.add_error(None,"That phone number is already registered or the flat has an active resident.")
    return render(request,"components/form_page.html",{"form":form,"title":"Edit resident" if item else "Add resident","subtitle":"Manage the owner and registered flat.","back":"residents"})
@management
def resident_detail(request,ident):
    db=ready(); item=doc(db.users,ident)
    if item["role"]!="resident":return redirect("residents")
    return render(request,"residents/detail.html",{"resident":display(item),"payments":payment_list(db,{"user_id":item["_id"]})})
@roles("admin")
@require_POST
def toggle(request,ident):
    db=ready(); item=doc(db.users,ident)
    if item["_id"]==request.portal_user["_id"]:
        messages.error(request,"You cannot deactivate your own account.");return redirect("staff")
    if item["role"]=="resident" and item["active"]:sync_dues(db,user=item)
    try:
        db.users.update_one({"_id":item["_id"],"active":item["active"]},{"$set":{"active":not item["active"],"updated_at":now()},"$inc":{"session_version":1}})
        messages.success(request,"Account status updated.")
    except DuplicateKeyError:messages.error(request,"The flat already has an active resident.")
    return redirect("residents" if item["role"]=="resident" else "staff")
@roles("admin")
def staff(request):
    return render(request,"residents/staff.html",{"items":displays(ready().users.find({"role":{"$in":["admin","chairman"]}}).sort("role",1))})
@roles("admin")
@require_http_methods(["GET","POST"])
def staff_form(request,ident=None):
    db=ready(); item=doc(db.users,ident) if ident else None
    if item and item["role"] not in ("admin","chairman"):return redirect("staff")
    form=StaffForm(request.POST or None,initial=item)
    if request.method=="POST" and form.is_valid():
        d={**form.cleaned_data,"updated_at":now()}
        if item and item["_id"]==request.portal_user["_id"] and d["role"]!="admin":form.add_error("role","You cannot remove your own admin role.")
        else:
            try:
                if item: db.users.update_one({"_id":item["_id"]},{"$set":d,"$inc":{"session_version":1}})
                else: db.users.insert_one({**d,"active":True,"created_at":now(),"session_version":0})
                messages.success(request,"Management account saved.");return redirect("staff")
            except DuplicateKeyError:form.add_error("phone","This mobile number is already registered.")
    return render(request,"components/form_page.html",{"form":form,"title":"Edit management account" if item else "Add management account","subtitle":"Assign portal permissions and mobile number.","back":"staff"})
