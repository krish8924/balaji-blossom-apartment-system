from django.shortcuts import render, redirect
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from .auth import roles
from .forms import ApartmentForm
from .context import ADDRESS
from .db import ready, now
@roles("admin")
@require_http_methods(["GET","POST"])
def settings_view(request):
    db=ready(); item=db.settings.find_one({"key":"apartment"}) or {"name":"Balaji Blossom Apartment","address":ADDRESS}
    form=ApartmentForm(request.POST or None,initial=item)
    if request.method=="POST" and form.is_valid():
        db.settings.update_one({"key":"apartment"},{"$set":{**form.cleaned_data,"updated_at":now()}},upsert=True)
        messages.success(request,"Apartment information saved."); return redirect("settings")
    return render(request,"components/form_page.html",{"form":form,"title":"Apartment settings","subtitle":"Manage the name and address on the portal and statements.","back":"dashboard"})
