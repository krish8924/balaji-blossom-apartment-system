import re
from django import forms
from .db import today
class PhoneField(forms.CharField):
    def __init__(self,**kwargs): super().__init__(max_length=10,min_length=10,**kwargs)
    def clean(self,value):
        value=super().clean(value)
        if not re.fullmatch(r"[0-9]{10}",value or ""): raise forms.ValidationError("Enter exactly 10 digits.")
        return value
class PeriodForm(forms.Form):
    month=forms.TypedChoiceField(choices=[(i,__import__("calendar").month_name[i]) for i in range(1,13)],coerce=int)
    year=forms.IntegerField(min_value=2000,max_value=2100)
class PaymentForm(PeriodForm):
    payment_date=forms.DateField(required=False,widget=forms.DateInput(attrs={"type":"date"}))
    transaction_reference=forms.CharField(required=False,max_length=100)
    def clean_payment_date(self):
        value=self.cleaned_data["payment_date"]
        if value and value>today(): raise forms.ValidationError("Payment date cannot be in the future.")
        return value
class StatementForm(forms.Form):
    from_month=forms.TypedChoiceField(choices=PeriodForm.base_fields["month"].choices,coerce=int)
    from_year=forms.IntegerField(min_value=2000,max_value=2100)
    to_month=forms.TypedChoiceField(choices=PeriodForm.base_fields["month"].choices,coerce=int)
    to_year=forms.IntegerField(min_value=2000,max_value=2100)
    def clean(self):
        d=super().clean()
        if len(d)==4:
            a=d["from_year"]*12+d["from_month"]; b=d["to_year"]*12+d["to_month"]
            if a>b or b-a>119: raise forms.ValidationError("Choose a valid date range of up to 120 months.")
        return d
class ProfileForm(forms.Form):
    name=forms.CharField(max_length=100)
    email=forms.EmailField(required=False,max_length=150)
class ResidentForm(ProfileForm):
    phone=PhoneField()
    flat_no = forms.ChoiceField(
        choices=[
            (f"{w}-{n}", f"{w}-{n}")
            for w in "AB"
            for n in range(1, 25)
            ]
            )
    maintenance_start=forms.DateField(widget=forms.DateInput(attrs={"type":"date"}),help_text="First month of liability (day is normalized to the first).")
    def clean_maintenance_start(self):
        d=self.cleaned_data["maintenance_start"]
        if d<today().replace(year=2000,month=1,day=1) or d>today(): raise forms.ValidationError("Choose a date between 2000 and today.")
        return d.replace(day=1)
class StaffForm(ProfileForm):
    phone=PhoneField()
    role=forms.ChoiceField(choices=[("chairman","Chairman"),("admin","Admin")])
class ContactForm(forms.Form):
    name=forms.CharField(max_length=100)
    role=forms.CharField(max_length=80)
    phone=PhoneField()
class AnnouncementForm(forms.Form):
    title=forms.CharField(max_length=150)
    description=forms.CharField(max_length=3000,widget=forms.Textarea(attrs={"rows":5}))
    date=forms.DateField(widget=forms.DateInput(attrs={"type":"date"}))
class ApartmentForm(forms.Form):
    name=forms.CharField(max_length=150)
    address=forms.CharField(max_length=350,widget=forms.Textarea(attrs={"rows":3}))
class ReviewForm(forms.Form):
    action=forms.ChoiceField(choices=[("verified","Verify"),("rejected","Reject")])
    review_note=forms.CharField(required=False,max_length=500)
    def clean(self):
        d=super().clean()
        if d.get("action")=="rejected" and not d.get("review_note"): raise forms.ValidationError("A rejection reason is required.")
        return d
