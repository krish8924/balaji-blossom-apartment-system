from .db import ready
ADDRESS="Balaji Blossom Apartment, Vinayak Nagar, Opposite PVG's College, Dindori Road, Nashik, Maharashtra 422004."
def portal(request):
    user=getattr(request,"portal_user",None)
    info={"name":"Balaji Blossom Apartment","address":ADDRESS}
    if user:
        try:
            saved=ready().settings.find_one({"key":"apartment"})
            if saved: info.update({k:saved[k] for k in ("name","address") if k in saved})
        except Exception: pass
    return {"me":user,"is_management":bool(user and user["role"] in ("admin","chairman")),"is_admin":bool(user and user["role"]=="admin"),"apartment_info":info}
