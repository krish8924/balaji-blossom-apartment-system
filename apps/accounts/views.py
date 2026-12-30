from django.shortcuts import render, redirect
from django.conf import settings
from django.contrib import messages
from django.views.decorators.http import require_http_methods, require_POST
from django import forms
from apps.core.forms import PhoneField, ProfileForm
from apps.core.auth import roles
from apps.core.db import ready, now
class LoginForm(forms.Form): phone=PhoneField()
@require_http_methods(["GET","POST"])
def login(request):
    if request.portal_user:return redirect("dashboard")
    form=LoginForm(request.POST or None)
    if request.method=="POST" and form.is_valid():
        if not settings.DEMO_LOGIN_ENABLED:
            form.add_error(None,"Phone-only access is disabled. Contact the administrator.")
        else:
            user=ready().users.find_one({"phone":form.cleaned_data["phone"],"active":True})
            if user:
                request.session.flush()
                request.session["uid"]=str(user["_id"])
                request.session["sv"]=user.get("session_version",0)
                return redirect("dashboard")
            form.add_error("phone","This mobile number is not registered or the account is inactive.")
    return render(request,"accounts/login.html",{"form":form,"enabled":settings.DEMO_LOGIN_ENABLED})
@require_POST
def logout(request):
    if request.portal_user:
        ready().users.update_one({"_id":request.portal_user["_id"]},{"$inc":{"session_version":1}})
    request.session.flush()
    return redirect("login")
@roles()
@require_http_methods(["GET","POST"])
def profile(request):
    u=request.portal_user; form=ProfileForm(request.POST or None,initial=u)
    if request.method=="POST" and form.is_valid():
        ready().users.update_one({"_id":u["_id"]},{"$set":{**form.cleaned_data,"updated_at":now()}})
        messages.success(request,"Profile updated.");return redirect("profile")
    return render(request,"accounts/profile.html",{"form":form})
