from django.core.management.base import BaseCommand,CommandError
from apps.core.db import ready,now
from apps.core.forms import StaffForm
from pymongo.errors import DuplicateKeyError
class Command(BaseCommand):
    help="Create a real initially registered admin or chairman (controlled phone-only environment). Does not overwrite."
    def add_arguments(self,parser):
        parser.add_argument("--name",required=True);parser.add_argument("--phone",required=True);parser.add_argument("--role",choices=["admin","chairman"],default="admin");parser.add_argument("--email",default="")
    def handle(self,*args,**options):
        form=StaffForm({k:options[k] for k in ("name","phone","role","email")})
        if not form.is_valid():raise CommandError(form.errors.as_text())
        try:ready().users.insert_one({**form.cleaned_data,"active":True,"created_at":now(),"updated_at":now(),"session_version":0})
        except DuplicateKeyError:raise CommandError("Phone already exists. No account changed.")
        self.stdout.write(self.style.SUCCESS("Management account created."))
