from django.shortcuts import render,redirect
from django.contrib import messages
from django.views.decorators.http import require_POST,require_http_methods
from django.http import HttpResponse
from apps.core.auth import roles,management
from apps.core.db import ready,doc,today,display
from apps.core.forms import PaymentForm,StatementForm,ReviewForm
from .services import *
from .pdf import make_statement
@roles()
def history(request):
    db=ready(); u=request.portal_user; manage=u["role"]!="resident"
    sync_dues(db,user=None if manage else u)
    q=filter_query(request.GET,manage)
    if not manage:q["user_id"]=u["_id"]
    rows=ledger(db,flat_no=q.get("flat_no") if manage else u["flat_no"],year=q.get("year"),month=q.get("month"),wing=q.get("wing"))
    if q.get("status"):rows=[r for r in rows if r["status"]==q["status"]]
    return render(request,"maintenance/history.html",{"payments":payment_list(db,q),"rows":rows,"summary":totals(rows),"payment_form":PaymentForm(initial={"month":today().month,"year":today().year}),"statement_form":StatementForm(initial={"from_month":1,"from_year":today().year,"to_month":today().month,"to_year":today().year}),"view_mode":request.GET.get("view","month"),**filter_context(request,db)})
@roles("resident")
@require_POST
def add_payment(request):
    form=PaymentForm(request.POST)
    if form.is_valid():
        try:submit(ready(),request.portal_user,form.cleaned_data);messages.success(request,"Payment submitted for verification.")
        except ValueError as e:messages.error(request,str(e))
    else:
        for e in form.errors.values():messages.error(request," ".join(e))
    return redirect("history")
@management
def queue(request):
    db=ready();q=filter_query(request.GET);q["status"]="pending"
    return render(request,"maintenance/queue.html",{"payments":payment_list(db,q),**filter_context(request,db)})
@management
@require_POST
def review_payment(request,ident):
    db=ready();p=doc(db.payments,ident);form=ReviewForm(request.POST)
    if form.is_valid():
        try:
            review(db,p,request.portal_user,form.cleaned_data["action"],form.cleaned_data["review_note"])
            messages.success(request,"Review saved successfully.")
        except ValueError as e:messages.error(request,str(e))
    else:
        for e in form.errors.values():messages.error(request," ".join(e))
    return redirect("queue")
@roles("resident")
@require_http_methods(["GET"])
def statement(request):
    db=ready();u=request.portal_user;form=StatementForm(request.GET)
    if not form.is_valid():
        return render(request,"components/form_page.html",{"form":form,"title":"Maintenance statement","subtitle":"Choose a valid period.","back":"history","method":"get"},status=400)
    x=form.cleaned_data; sync_dues(db,user=u)
    start=(x["from_year"],x["from_month"]);end=(x["to_year"],x["to_month"])
    rows={ (r["year"],r["month"]):r for r in ledger(db,flat_no=u["flat_no"]) }
    result=[]
    for y,m in months(start,end):
        result.append(rows.get((y,m),{"period":label(y,m),"amount":0,"status":"not_applicable","payment_date":None,"outstanding":0}))
    info=db.settings.find_one({"key":"apartment"}) or {}
    pdf=make_statement(u,result,start,end,info)
    response=HttpResponse(pdf,content_type="application/pdf")
    response["Content-Disposition"]=f'attachment; filename="maintenance-{u["flat_no"]}-{start[0]}-{start[1]:02d}-to-{end[0]}-{end[1]:02d}.pdf"'
    return response
