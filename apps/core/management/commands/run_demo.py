from django.core.management.base import BaseCommand,CommandError
from django.conf import settings
from django.core.management import call_command
from apps.core.seed import seed_demo
class Command(BaseCommand):
    help="Run an isolated in-memory demo (requires MONGO_MOCK=true and DEBUG=true)."
    def add_arguments(self,parser):parser.add_argument("addrport",nargs="?",default="127.0.0.1:8000")
    def handle(self,*args,**options):
        if not settings.MONGO_MOCK or not settings.DEBUG or not settings.DEMO_LOGIN_ENABLED:
            raise CommandError("Set DEBUG=true, MONGO_MOCK=true and DEMO_LOGIN_ENABLED=true first.")
        seed_demo()
        call_command("runserver",options["addrport"],use_reloader=False)
