import logging
from django.shortcuts import render
from django.conf import settings
from pymongo.errors import PyMongoError
from bson import ObjectId
from .db import ready, display
logger=logging.getLogger(__name__)
class PortalMiddleware:
    def __init__(self,get_response): self.get_response=get_response
    def __call__(self,request):
        request.portal_user=None
        try:
            if request.session.get("uid") and settings.DEMO_LOGIN_ENABLED:
                try: uid=ObjectId(request.session["uid"])
                except Exception: uid=None
                user=ready().users.find_one({"_id":uid,"active":True})
                if user and user.get("session_version",0)==request.session.get("sv",0):
                    request.portal_user=display(user)
                else: request.session.flush()
        except PyMongoError:
            logger.warning("Database unavailable while checking account")
            return render(request,"error.html",{"error_title":"Service temporarily unavailable","error_message":"Please try again later."},status=503)
        return self.get_response(request)
    def process_exception(self,request,exception):
        if isinstance(exception,PyMongoError):
            logger.warning("MongoDB operation failed (%s)",type(exception).__name__)
            return render(request,"error.html",{"error_title":"Database unavailable","error_message":"The request could not be completed. Please check the database connection and try again."},status=503)
