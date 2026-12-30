from django.urls import path
from apps.accounts import views as accounts
from apps.dashboard import views as dashboard
from apps.residents import views as residents
from apps.maintenance import views as maintenance
from apps.apartment import views as apartment
from apps.contacts import views as contacts
from apps.announcements import views as announcements
from apps.reports import views as reports
from apps.core import views as core
urlpatterns=[
path("",accounts.login,name="login"),path("logout/",accounts.logout,name="logout"),path("profile/",accounts.profile,name="profile"),path("dashboard/",dashboard.dashboard,name="dashboard"),
path("residents/",residents.residents,name="residents"),path("residents/add/",residents.resident_form,name="resident_add"),path("residents/<str:ident>/",residents.resident_detail,name="resident_detail"),path("residents/<str:ident>/edit/",residents.resident_form,name="resident_edit"),path("users/<str:ident>/toggle/",residents.toggle,name="user_toggle"),path("staff/",residents.staff,name="staff"),path("staff/add/",residents.staff_form,name="staff_add"),path("staff/<str:ident>/edit/",residents.staff_form,name="staff_edit"),
path("maintenance/",maintenance.history,name="history"),path("maintenance/add/",maintenance.add_payment,name="payment_add"),path("maintenance/queue/",maintenance.queue,name="queue"),path("maintenance/<str:ident>/review/",maintenance.review_payment,name="payment_review"),path("maintenance/statement/",maintenance.statement,name="statement"),
path("apartment/",apartment.layout,name="layout"),path("contacts/",contacts.contacts,name="contacts"),path("contacts/add/",contacts.contact_form,name="contact_add"),path("contacts/<str:ident>/edit/",contacts.contact_form,name="contact_edit"),path("contacts/<str:ident>/delete/",contacts.delete_contact,name="contact_delete"),
path("announcements/",announcements.announcements,name="announcements"),path("announcements/add/",announcements.announcement_form,name="announcement_add"),path("announcements/<str:ident>/edit/",announcements.announcement_form,name="announcement_edit"),path("announcements/<str:ident>/delete/",announcements.delete_announcement,name="announcement_delete"),
path("reports/",reports.reports,name="reports"),path("settings/",core.settings_view,name="settings")]
