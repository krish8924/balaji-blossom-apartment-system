from django.core.management.base import BaseCommand,CommandError
from apps.core.db import ready
from apps.core.seed import seed_demo
from pymongo.errors import PyMongoError
class Command(BaseCommand):
    help="Create indexes and all 48 flats. Optional non-destructive placeholder demo accounts."
    def add_arguments(self,parser):parser.add_argument("--demo",action="store_true",help="Insert demo accounts and contacts. Never use real data with test phone numbers.")
    def handle(self,*args,**opts):
        try:
            db=ready()
            if opts["demo"]:
                created=seed_demo(db)
                self.stdout.write(self.style.SUCCESS(f"Demo accounts created: {', '.join(created) or 'none (already present or occupied)'}."))
            self.stdout.write(self.style.SUCCESS(f"MongoDB initialized: {db.flats.count_documents({})} flat records."))
        except PyMongoError as exc:raise CommandError(f"MongoDB initialization failed ({type(exc).__name__}). Check URI, credentials and network access.")
