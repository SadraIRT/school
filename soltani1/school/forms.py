from django import forms
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
from .models import *

def textfield(label, size=120, **kw):
    return forms.CharField(label=label,max_length=size,**kw)

def select(label, items):
    return forms.ChoiceField(label=label, choices=choices(items))

def students():
    return Profile.objects.filter(role="student").select_related("user","room").order_by("room_id","user__first_name")

def digits(value):
    return value.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩","01234567890123456789"))

class Jalali(forms.CharField):
    def __init__(self,label,**kw):
        super().__init__(label=label,widget=forms.TextInput(attrs={"placeholder":"۱۴۰۵/۰۹/۱۲","dir":"ltr"}),**kw)
    def clean(self,value):
        value=super().clean(value)
        if not value:
            return None
        try:
            return jdatetime.date(*map(int,digits(value).replace("-","/").split("/"))).togregorian()
        except (ValueError,TypeError,OverflowError):
            raise ValidationError("تاریخ شمسی را به شکل سال/ماه/روز وارد کنید.")

class RoomForm(forms.ModelForm):
    class Meta:
        model=Room
        fields=["level","track","label"]
        labels={"level":"پایه","track":"رشته","label":"نام کلاس (مثلاً الف)"}

class AccountForm(forms.Form):
    name=textfield("نام و نام خانوادگی")
    national_id=textfield("کد ملی",10)
    password=forms.CharField(label="رمز اولیه",min_length=8,widget=forms.PasswordInput)
    def clean_national_id(self):
        value=digits(self.cleaned_data["national_id"])
        if len(value)!=10 or not value.isascii() or not value.isdigit():
            raise ValidationError("کد ملی باید ده رقم باشد.")
        if User.objects.filter(username=value).exists():
            raise ValidationError("این کد ملی قبلاً ثبت شده است.")
        return value

class StudentForm(AccountForm):
    room=forms.ModelChoiceField(label="پایه، رشته و کلاس",queryset=Room.objects.all())

class StaffForm(AccountForm):
    role=forms.ChoiceField(label="نقش",choices=[("teacher","معلم"),("deputy","معاون")])

class AssignForm(forms.ModelForm):
    teacher=forms.ModelChoiceField(label="معلم",queryset=Profile.objects.filter(role="teacher"))
    class Meta:
        model=Assignment
        fields=["teacher","room","subject"]
        labels={"room":"کلاس","subject":"درس"}

class GradeForm(forms.Form):
    student=forms.ModelChoiceField(label="دانش‌آموز",queryset=students())
    period=select("دورهٔ نمره",PERIODS)
    title=textfield("عنوان ارزیابی",100,required=False)
    term_title=forms.ChoiceField(label="عنوان ارزیابی ترم",choices=choices(["مستمر","پایانی"]),required=False,widget=forms.RadioSelect)
    absent=forms.BooleanField(label="غیبت در آزمون",required=False)
    score=forms.DecimalField(label="نمره از ۲۰",min_value=0,max_value=20,decimal_places=2,max_digits=4,required=False)
    final=forms.BooleanField(label="تأیید به‌عنوان نمرهٔ کارنامهٔ این دوره",required=False)
    def __init__(self,*args,assignment,**kw):
        super().__init__(*args,**kw)
        self.fields["student"].queryset=students().filter(room=assignment.room)
    def clean(self):
        data=super().clean()
        term_title=data.pop("term_title","")
        if data.get("period") in ("ترم اول","ترم دوم"):
            if not term_title:
                self.add_error("term_title","مستمر یا پایانی را انتخاب کنید.")
            data["title"]=term_title
        elif not data.get("title"):
            self.add_error("title","عنوان ارزیابی را بنویسید.")
        if data.get("absent"):
            data["score"]=None
        elif data.get("score") is None and "score" not in self.errors:
            self.add_error("score","نمره را وارد کنید یا غیبت در آزمون را علامت بزنید.")
        return data

def report_date(label,required=True,initial=None):
    return forms.DateField(label=label,required=required,initial=initial,input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(format="%Y-%m-%d",attrs={"type":"date","data-calendar":"persian"}))

def session_today():
    return today().togregorian()

class ReportForm(forms.Form):
    date=report_date("تاریخ جلسه",initial=session_today)
    body=textfield("گزارش جلسه",4000,widget=forms.Textarea)
    homework=textfield("تکلیف (اختیاری)",2000,widget=forms.Textarea,required=False)
    due=report_date("موعد تحویل تکلیف (اختیاری)",required=False)
    def clean(self):
        data=super().clean()
        if data.get("due") and (not data.get("homework") or (data.get("date") and data["due"]<data["date"])):
            self.add_error("due","برای تعیین موعد، تکلیف بنویسید و تاریخی از روز جلسه به بعد انتخاب کنید.")
        return data

class MultiInput(forms.ClearableFileInput):
    allow_multiple_selected=True

class Files(forms.FileField):
    widget=MultiInput
    def clean(self,data,initial=None):
        files=[super(Files,self).clean(item) for item in (data or [])]
        if len(files)>5 or any(file.size>10*1024*1024 or not file.name.lower().endswith((".pdf",".png",".jpg",".jpeg",".docx")) for file in files):
            raise ValidationError("حداکثر ۵ فایل PDF، تصویر یا Word، هر کدام تا ۱۰ مگابایت.")
        return files

class ExamForm(forms.Form):
    kind=select("نوع آزمون",EXAMS)
    topic=textfield("مبحث آزمون")
    date=Jalali("تاریخ برگزاری",initial=today)
    files=Files(label="نمونه‌سؤال یا درسنامه (اختیاری)",required=False)

class IncidentForm(forms.Form):
    student=forms.ModelChoiceField(label="دانش‌آموز",queryset=students())
    kind=select("نوع ثبت",["غیبت","تأخیر","مورد انضباطی"])
    date=Jalali("تاریخ",initial=today)
    body=textfield("توضیح",300,required=False)

class HonorForm(forms.ModelForm):
    class Meta:
        model=Honor
        fields=["title","body"]
        labels={"title":"عنوان افتخار","body":"شرح افتخار"}

class PhotoForm(forms.Form):
    photo=forms.FileField(label="عکس مدرسه (JPEG یا PNG، تا ۵ مگابایت)")
    def clean_photo(self):
        file=self.cleaned_data["photo"]
        magic=file.read(8)
        file.seek(0)
        if file.size>5242880 or not (magic.startswith(bytes.fromhex("ffd8ff")) or magic==bytes.fromhex("89504e470d0a1a0a")):
            raise ValidationError("یک عکس معتبر JPEG یا PNG انتخاب کنید.")
        self.mime="image/png" if magic[0]==137 else "image/jpeg"
        return file
