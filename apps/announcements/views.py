from django.shortcuts import render,redirect
from django.contrib import messages
from django.views.decorators.http import require_http_methods,require_POST
from apps.core.auth import roles,management
from apps.core.db import ready,doc,displays,now,today
from apps.core.forms import AnnouncementForm
@roles()
def announcements(request):
    q={} if request.portal_user["role"]!="resident" else {"date":{"$lte":today().isoformat()}}
    return render(request,"announcements/list.html",{"items":displays(ready().announcements.find(q).sort("date",-1))})
@management
@require_http_methods(["GET","POST"])
def announcement_form(request,ident=None):
    db=ready();item=doc(db.announcements,ident) if ident else None
    form=AnnouncementForm(request.POST or None,initial=item or {"date":today()})
    if request.method=="POST" and form.is_valid():
        d={**form.cleaned_data,"updated_at":now()};d["date"]=d["date"].isoformat()
        if item:db.announcements.update_one({"_id":item["_id"]},{"$set":d})
        else:db.announcements.insert_one({**d,"created_by":request.portal_user["_id"],"author":request.portal_user["name"],"created_at":now()})
        messages.success(request,"Announcement saved.");return redirect("announcements")
    return render(request,"components/form_page.html",{"form":form,"title":"Edit announcement" if item else "Publish announcement","subtitle":"Share an update with residents.","back":"announcements"})
@management
@require_POST
def delete_announcement(request,ident):
    db=ready();item=doc(db.announcements,ident);db.announcements.delete_one({"_id":item["_id"]});messages.success(request,"Announcement removed.");return redirect("announcements")
