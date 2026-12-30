"""Optional Playwright browser smoke test. Starts a fresh mock portal server.
Set CHROMIUM_PATH if using a custom Chromium binary, otherwise install Playwright Chromium.
"""
import os,subprocess,sys,time,tempfile
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
BASE="http://127.0.0.1:8765"
env={**os.environ,"DEBUG":"true","MONGO_MOCK":"true","DEMO_LOGIN_ENABLED":"true","DJANGO_SECRET_KEY":"browser-test-only"}
log=tempfile.TemporaryFile()
proc=subprocess.Popen([sys.executable,"manage.py","run_demo","127.0.0.1:8765"],cwd=ROOT,env=env,stdout=log,stderr=log)
try:
    for _ in range(80):
        try:
            with urlopen(BASE,timeout=1) as r:
                if r.status==200:break
        except Exception:time.sleep(.25)
    else:
        log.seek(0);raise RuntimeError("Server did not start: "+log.read().decode(errors="replace"))
    with sync_playwright() as p:
        opts={"headless":True,"args":["--no-sandbox","--disable-dev-shm-usage"]}
        if os.environ.get("CHROMIUM_PATH"):opts["executable_path"]=os.environ["CHROMIUM_PATH"]
        browser=p.chromium.launch(**opts)
        desktop=browser.new_context(viewport={"width":1440,"height":1000},accept_downloads=True)
        page=desktop.new_page();errors=[];bad_assets=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.on("response",lambda r:bad_assets.append((r.url,r.status)) if "/static/" in r.url and r.status>=400 else None)
        page.on("dialog",lambda d:d.accept())
        def sign_in(number):
            page.goto(BASE);page.locator("#id_phone").fill(number);page.locator(".login-submit").click();page.wait_for_url("**/dashboard/")
        def sign_out():
            page.locator(".logout-btn").click();page.wait_for_url(BASE+"/")
        sign_in("9000000001")
        page.wait_for_function("window.Chart && Chart.getChart('monthlyChart') && document.querySelectorAll('svg.lucide').length>0")
        page.wait_for_timeout(800)
        assert page.locator("canvas").count()==4
        assert page.locator(".sidebar").is_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        screenshot=os.environ.get("BROWSER_SCREENSHOT_DIR")
        if screenshot:
            Path(screenshot).mkdir(parents=True,exist_ok=True)
            page.screenshot(path=str(Path(screenshot)/"management.png"),full_page=True)
        for path in ["residents/","residents/add/","staff/","apartment/","maintenance/","maintenance/queue/","contacts/","announcements/","reports/","profile/","settings/"]:
            assert page.goto(BASE+"/"+path).status==200,path
        page.goto(BASE+"/apartment/")
        assert page.locator(".flat-card").count()==48
        page.locator(".flat-card").first.click()
        page.locator(".modal.show").wait_for()
        page.locator(".modal.show .btn-close").click()
        page.locator(".modal.show").wait_for(state="hidden")
        sign_out();sign_in("9000000004")
        if screenshot:page.screenshot(path=str(Path(screenshot)/"resident.png"),full_page=True)
        page.goto(BASE+"/maintenance/")
        page.get_by_role("button",name="Add payment").click()
        page.locator("#paymentModal.show").wait_for()
        page.locator("#id_transaction_reference").fill("BROWSER-UTR")
        page.locator("#paymentModal").get_by_role("button",name="Submit payment").click()
        page.get_by_text("Payment submitted for verification.").wait_for()
        page.get_by_role("button",name="Add payment").click()
        page.locator("#paymentModal.show").wait_for()
        page.locator("#paymentModal").get_by_role("button",name="Submit payment").click()
        page.get_by_text("A pending or verified payment already exists",exact=False).wait_for()
        sign_out();sign_in("9000000002")
        page.goto(BASE+"/maintenance/queue/");page.get_by_role("button",name="Review",exact=True).first.click()
        page.locator(".modal.show").wait_for()
        page.locator(".modal.show select[name=action]").select_option("verified")
        page.locator(".modal.show").get_by_role("button",name="Save decision").click()
        page.get_by_text("Review saved successfully.").wait_for()
        sign_out();sign_in("9000000004")
        page.goto(BASE+"/maintenance/?view=date");page.get_by_text("Verified",exact=True).first.wait_for()
        page.get_by_role("button",name="Statement").click();page.locator("#statementModal.show").wait_for()
        with page.expect_download() as download:page.locator("#statementModal").get_by_role("button",name="Download PDF").click()
        assert download.value.suggested_filename.endswith(".pdf")
        assert Path(download.value.path()).read_bytes().startswith(b"%PDF")
        mobile=browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1)
        m=mobile.new_page();m.goto(BASE);m.locator("#id_phone").fill("9000000004");m.locator(".login-submit").click();m.wait_for_url("**/dashboard/")
        assert m.evaluate("document.documentElement.scrollWidth <= innerWidth")
        m.locator("#sidebar-toggle").click();m.locator(".sidebar.open").wait_for()
        m.get_by_role("link",name="Maintenance",exact=True).click();m.wait_for_url("**/maintenance/")
        assert m.evaluate("document.documentElement.scrollWidth <= innerWidth")
        m.get_by_role("button",name="Add payment").click();m.locator("#paymentModal.show").wait_for()
        m.wait_for_function("getComputedStyle(document.querySelector('#paymentModal')).opacity === '1'")
        m.wait_for_timeout(300)
        if screenshot:m.screenshot(path=str(Path(screenshot)/"mobile.png"))
        m.locator("#paymentModal .btn-close").click();m.locator("#paymentModal.show").wait_for(state="hidden")
        assert not bad_assets,bad_assets
        assert not errors,errors
        print("PASS: HTTP server, desktop dashboard and charts, local CSS/JS, all management routes, 48-flat modal, resident payment/duplicate, chairman verification, downloaded PDF, mobile responsive layout and navigation, animated modal states; no JS errors or failed static requests.")
        browser.close()
finally:
    proc.terminate()
    try:proc.wait(timeout=10)
    except subprocess.TimeoutExpired:proc.kill()
