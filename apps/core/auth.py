from functools import wraps
from django.shortcuts import redirect, render
from django.http import HttpResponseForbidden
def roles(*allowed):
    def decorate(fn):
        @wraps(fn)
        def wrapped(request,*args,**kwargs):
            if not request.portal_user: return redirect("login")
            if allowed and request.portal_user["role"] not in allowed:
                return render(request,"error.html",{"error_title":"Access restricted","error_message":"Your account does not have permission to access this page."},status=403)
            return fn(request,*args,**kwargs)
        return wrapped
    return decorate
management=roles("admin","chairman")
