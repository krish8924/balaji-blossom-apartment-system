from pymongo.errors import DuplicateKeyError
from .db import ready,now,today
from apps.maintenance.services import sync_dues
DEMO_ACCOUNTS=[
("Demo Administrator","9000000001","admin",None),
("Demo Chairman One","9000000002","chairman",None),
("Demo Chairman Two","9000000003","chairman",None),
("Demo Resident","9000000004","resident","A-1")]
def seed_demo(db=None):
    db=db if db is not None else ready()
    created=[]
    for name,phone,role,flat in DEMO_ACCOUNTS:
        if db.users.find_one({"phone":phone}):continue
        item={"name":name,"phone":phone,"role":role,"email":"","active":True,"created_at":now(),"updated_at":now(),"session_version":0,"demo":True}
        if flat:
            if db.users.find_one({"flat_no":flat,"role":"resident","active":True}):continue
            item.update(flat_no=flat,wing=flat[0],floor=(int(flat.split("-")[1]) - 1) // 6 + 1,maintenance_start=today().replace(month=1,day=1).isoformat())
        try:db.users.insert_one(item);created.append(phone)
        except DuplicateKeyError:pass
    for role,name,phone in [("Chairman 1","Demo Chairman One","9000000002"),("Chairman 2","Demo Chairman Two","9000000003"),("Plumber","Demo plumber","9000000005"),("Electrician","Demo electrician","9000000006"),("Carpenter","Demo carpenter","9000000007")]:
        if not db.contacts.find_one({"role":role}):
            db.contacts.insert_one({"role":role,"name":name,"phone":phone,"created_at":now(),"updated_at":now(),"demo":True})
    if not db.announcements.find_one({"title":"Welcome to Balaji Blossom","demo":True}):
        db.announcements.insert_one({"title":"Welcome to Balaji Blossom","description":"Use this portal to submit maintenance details, check outstanding dues and stay informed about apartment notices.","author":"Demo management","created_at":now(),"updated_at":now(),"date":today().isoformat(),"demo":True})
    sync_dues(db)
    return created
