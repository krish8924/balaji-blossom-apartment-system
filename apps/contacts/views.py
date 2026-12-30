from django.shortcuts import render,redirect
from django.contrib import messages
from django.views.decorators.http import require_http_methods,require_POST
from apps.core.auth import roles
from apps.core.db import ready,doc,displays,now
from apps.core.forms import ContactForm
@roles()
def contacts(request):
    return render(request,"contacts/list.html",{"items":displays(ready().contacts.find().sort("role",1))})
@roles("admin")
@require_http_methods(["GET","POST"])
def contact_form(request,ident=None):
    db=ready();item=doc(db.contacts,ident) if ident else None
    form=ContactForm(request.POST or None,initial=item)
    if request.method=="POST" and form.is_valid():
        d={**form.cleaned_data,"updated_at":now()}
        if item:db.contacts.update_one({"_id":item["_id"]},{"$set":d})
        else:db.contacts.insert_one({**d,"created_at":now()})
        messages.success(request,"Contact saved.");return redirect("contacts")
    return render(request,"components/form_page.html",{"form":form,"title":"Edit contact" if item else "Add contact","subtitle":"Add a person to the apartment directory.","back":"contacts"})
@roles("admin")
@require_POST
def delete_contact(request,ident):
    db=ready();item=doc(db.contacts,ident);db.contacts.delete_one({"_id":item["_id"]});messages.success(request,"Contact removed.");return redirect("contacts")
