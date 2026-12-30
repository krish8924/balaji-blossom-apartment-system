from functools import lru_cache
from django.conf import settings
from pymongo import MongoClient, ASCENDING
from bson import ObjectId
from bson.errors import InvalidId
from datetime import datetime, timezone
from django.http import Http404
from pymongo.errors import DuplicateKeyError
from django.utils import timezone as djtz

def now(): return datetime.now(timezone.utc)
def today(): return djtz.localdate()

@lru_cache
def database():
    if settings.MONGO_MOCK:
        import mongomock
        client = mongomock.MongoClient(tz_aware=True)
    else:
        client = MongoClient(settings.MONGO_URI, serverSelectionTimeoutMS=5000, connectTimeoutMS=5000, tz_aware=True)
    return client[settings.MONGO_DB]

def init_indexes(db=None):
    if db is None: db=database()
    db.users.create_index("phone", unique=True)
    db.users.create_index("flat_no", unique=True, partialFilterExpression={"active":True,"role":"resident"})
    db.users.create_index([("role",1),("active",1)])
    db.flats.create_index("flat_no", unique=True)
    db.payments.create_index([("flat_no",1),("year",1),("month",1)],unique=True,partialFilterExpression={"active_submission":True})
    db.payments.create_index([("user_id",1),("year",1),("month",1)])
    db.payments.create_index([("status",1),("payment_date",1)])
    db.maintenance_dues.create_index([("flat_no",1),("year",1),("month",1)],unique=True)
    db.announcements.create_index("date")
    db.contacts.create_index("role")
    db.settings.create_index("key",unique=True)

@lru_cache
def ready():
    db=database()
    init_indexes(db)
    for wing in ("A","B"):
        for floor in range(1,5):
            for pos in range(1,7):
                no = f"{wing}-{(floor - 1) * 6 + pos}"
                try: db.flats.update_one({"flat_no":no},{"$setOnInsert":{"flat_no":no,"wing":wing,"floor":floor}},upsert=True)
                except DuplicateKeyError: pass
    return db

def doc(collection, ident):
    try: result=collection.find_one({"_id":ObjectId(ident)})
    except (ValueError,TypeError,InvalidId): raise Http404("Record not found")
    if not result: raise Http404("Record not found")
    return result

def display(d):
    if d is None: return None
    return {**d, "id":str(d["_id"])}

def displays(items): return [display(x) for x in items]
