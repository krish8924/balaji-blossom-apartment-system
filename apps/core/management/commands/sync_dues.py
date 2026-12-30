from django.core.management.base import BaseCommand
from apps.core.db import ready
from apps.maintenance.services import sync_dues
class Command(BaseCommand):
    help="Materialize applicable dues for active flat owners; safe to run repeatedly."
    def handle(self,*args,**kwargs):
        db=ready();sync_dues(db);self.stdout.write(self.style.SUCCESS("Monthly dues synchronized."))
