from django.test import SimpleTestCase,Client,override_settings
from django.urls import reverse
from datetime import date
from apps.core.db import database,ready,today
from apps.core.seed import seed_demo
from apps.maintenance.services import sync_dues,ledger,totals,submit,review
from pymongo.errors import DuplicateKeyError
from django.contrib.staticfiles import finders
@override_settings(MONGO_MOCK=True,DEMO_LOGIN_ENABLED=True,SECURE_SSL_REDIRECT=False,SESSION_COOKIE_SECURE=False,CSRF_COOKIE_SECURE=False)
class PortalTests(SimpleTestCase):
    def setUp(self):
        ready.cache_clear();database.cache_clear()
        self.db=ready();seed_demo(self.db)
        self.client=Client()
        self.resident=self.db.users.find_one({"role":"resident"})
        self.chair=self.db.users.find_one({"role":"chairman"})
        self.admin=self.db.users.find_one({"role":"admin"})
    def login(self,role="resident"):
        u=self.db.users.find_one({"role":role});return self.client.post("/",{"phone":u["phone"]})
    def period(self,month=None):
        d=today();return {"month":month or d.month,"year":d.year,"payment_date":d.isoformat(),"transaction_reference":"UTR-123"}
    def test_login_all_roles(self):
        for role in ("resident","chairman","admin"):
            self.assertRedirects(self.login(role),"/dashboard/",fetch_redirect_response=False)
            r=self.client.get("/dashboard/");self.assertEqual(r.status_code,200)
            self.assertContains(r,"Welcome" if role=="resident" else "Management overview")
            self.client.post("/logout/")
        for u in self.db.users.find({"role":"chairman"}):
            self.assertEqual(self.client.post("/",{"phone":u["phone"]}).status_code,302)
            self.client.post("/logout/")
    def test_invalid_login_and_disabled_account(self):
        self.assertContains(self.client.post("/",{"phone":"0000000000"}),"not registered")
        self.assertContains(self.client.post("/",{"phone":"123"}),"at least 10")
        self.db.users.update_one({"_id":self.resident["_id"]},{"$set":{"active":False}})
        self.assertContains(self.client.post("/",{"phone":self.resident["phone"]}),"inactive")
    def test_permissions_and_csrf(self):
        self.assertRedirects(self.client.get("/reports/"),"/",fetch_redirect_response=False)
        self.login()
        for path in ("/reports/","/residents/","/apartment/","/maintenance/queue/","/staff/","/settings/","/residents/add/"):
            self.assertEqual(self.client.get(path).status_code,403,path)
        p=submit(self.db,self.resident,{"year":today().year,"month":today().month})
        self.assertEqual(self.client.post(f"/maintenance/{p}/review/",{"action":"verified"}).status_code,403)
        self.assertEqual(Client(enforce_csrf_checks=True).post("/",{"phone":self.resident["phone"]}).status_code,403)
    def test_submit_duplicate_verify_and_reject(self):
        self.login()
        self.client.post("/maintenance/add/",self.period())
        self.client.post("/maintenance/add/",self.period())
        p=self.db.payments.find_one();self.assertEqual(self.db.payments.count_documents({}),1)
        self.assertEqual(p["amount"],800);self.assertEqual(p["status"],"pending")
        self.client.post("/logout/");self.login("chairman")
        self.client.post(f"/maintenance/{p['_id']}/review/",{"action":"rejected","review_note":""})
        self.assertEqual(self.db.payments.find_one({"_id":p["_id"]})["status"],"pending")
        self.client.post(f"/maintenance/{p['_id']}/review/",{"action":"rejected","review_note":"Incorrect reference"})
        rejected=self.db.payments.find_one({"_id":p["_id"]})
        self.assertEqual(rejected["status"],"rejected");self.assertEqual(len(rejected["audit"]),1)
        self.client.post("/logout/");self.login();self.client.post("/maintenance/add/",self.period())
        self.assertEqual(self.db.payments.count_documents({}),2)
        new=self.db.payments.find_one({"status":"pending"})
        self.client.post("/logout/");self.login("chairman")
        self.client.post(f"/maintenance/{new['_id']}/review/",{"action":"verified","review_note":"Matched"})
        self.client.post(f"/maintenance/{new['_id']}/review/",{"action":"rejected","review_note":"Too late"})
        self.assertEqual(self.db.payments.find_one({"_id":new["_id"]})["status"],"verified")
        self.assertEqual(totals(ledger(self.db,flat_no=self.resident["flat_no"]))["verified"],800)
    def test_due_boundary_and_idempotence(self):
        self.db.maintenance_dues.delete_many({})
        self.resident["maintenance_start"]="2025-01-01"
        sync_dues(self.db,date(2025,1,10),self.resident)
        self.assertEqual(self.db.maintenance_dues.count_documents({}),0)
        sync_dues(self.db,date(2025,1,11),self.resident)
        sync_dues(self.db,date(2025,2,10),self.resident)
        self.assertEqual(self.db.maintenance_dues.count_documents({}),1)
        self.assertEqual(totals(ledger(self.db,date(2025,2,10)))["outstanding"],800)
        sync_dues(self.db,date(2025,2,11),self.resident)
        self.assertEqual(self.db.maintenance_dues.count_documents({}),2)
        p=submit(self.db,self.resident,{"year":2025,"month":1},date(2025,2,11))
        self.assertEqual(totals(ledger(self.db,date(2025,2,11)))["outstanding"],1600)
        review(self.db,self.db.payments.find_one({"_id":p}),self.chair,"verified","")
        self.assertEqual(totals(ledger(self.db,date(2025,2,11)))["outstanding"],800)
    def test_profile_phone_read_only(self):
        self.login();self.client.post("/profile/",{"name":"Updated Name","email":"new@example.com","phone":"9999999999"})
        self.assertEqual(self.db.users.find_one({"_id":self.resident["_id"]})["phone"],self.resident["phone"])
        self.assertEqual(self.db.users.find_one({"_id":self.resident["_id"]})["name"],"Updated Name")
    def test_admin_add_unique_and_layout(self):
        self.login("admin")
        data={"name":"New Owner","phone":"9000000011","email":"owner@example.com","flat_no":"B-406","maintenance_start":today().isoformat()}
        self.assertEqual(self.client.post("/residents/add/",data).status_code,302)
        self.assertEqual(self.db.users.count_documents({"phone":"9000000011"}),1)
        self.assertContains(self.client.post("/residents/add/",{**data,"phone":"9000000012"}),"active resident")
        self.assertContains(self.client.post("/residents/add/",{**data,"flat_no":"B-405"}),"phone number is already registered")
        r=self.client.get("/apartment/");self.assertEqual(r.status_code,200)
        self.assertContains(r,'class="flat-card',count=48);self.assertContains(r,"B-406")
        u=self.db.users.find_one({"phone":"9000000011"})
        self.client.post(f"/users/{u['_id']}/toggle/")
        self.assertFalse(self.db.users.find_one({"_id":u["_id"]})["active"])
        self.client.post(f"/users/{u['_id']}/toggle/")
        self.assertTrue(self.db.users.find_one({"_id":u["_id"]})["active"])
    def test_reports_and_pdf(self):
        p=submit(self.db,self.resident,{"year":today().year,"month":today().month})
        review(self.db,self.db.payments.find_one({"_id":p}),self.admin,"verified","Matched")
        self.login("admin")
        r=self.client.get("/reports/");self.assertEqual(r.status_code,200);self.assertEqual(r.context["summary"]["verified"],800)
        csv=self.client.get("/reports/",{"export":"ledger"});self.assertIn(b"verified",csv.content)
        self.client.post("/logout/");self.login()
        r=self.client.get("/maintenance/statement/",{"from_month":1,"from_year":today().year,"to_month":today().month,"to_year":today().year})
        self.assertEqual(r.status_code,200);self.assertEqual(r["Content-Type"],"application/pdf");self.assertTrue(r.content.startswith(b"%PDF"))
    def test_pages_and_static(self):
        for role,paths in [("admin",["/residents/","/residents/add/","/staff/","/staff/add/","/apartment/","/maintenance/","/maintenance/queue/","/contacts/","/contacts/add/","/announcements/","/announcements/add/","/reports/","/profile/","/settings/"]),("resident",["/maintenance/","/maintenance/?view=date","/contacts/","/announcements/","/profile/"])]:
            self.login(role)
            for path in paths:self.assertEqual(self.client.get(path).status_code,200,path)
            self.client.post("/logout/")
        for f in ("css/portal.css","js/portal.js","vendor/bootstrap.min.css","vendor/lucide.min.js","vendor/chart.umd.min.js"):
            self.assertTrue(finders.find(f),f)
    def test_content_management(self):
        self.login("admin")
        self.assertEqual(self.client.post("/contacts/add/",{"name":"New plumber","role":"Maintenance","phone":"9000000020"}).status_code,302)
        c=self.db.contacts.find_one({"phone":"9000000020"})
        self.assertEqual(self.client.post(f"/contacts/{c['_id']}/edit/",{"name":"Edited plumber","role":"Maintenance","phone":"9000000020"}).status_code,302)
        self.client.post(f"/contacts/{c['_id']}/delete/")
        self.assertIsNone(self.db.contacts.find_one({"_id":c["_id"]}))
        self.client.post("/logout/");self.login("chairman")
        self.assertEqual(self.client.post("/announcements/add/",{"title":"Test notice","description":"Meeting tomorrow","date":today().isoformat()}).status_code,302)
        a=self.db.announcements.find_one({"title":"Test notice"})
        self.client.post(f"/announcements/{a['_id']}/edit/",{"title":"Updated notice","description":"Meeting tomorrow","date":today().isoformat()})
        self.client.post(f"/announcements/{a['_id']}/delete/")
        self.assertIsNone(self.db.announcements.find_one({"_id":a["_id"]}))
    def test_seed_non_overwrite(self):
        self.db.users.update_one({"_id":self.resident["_id"]},{"$set":{"name":"Changed"}})
        seed_demo(self.db)
        self.assertEqual(self.db.users.count_documents({}),4)
        self.assertEqual(self.db.users.find_one({"_id":self.resident["_id"]})["name"],"Changed")
