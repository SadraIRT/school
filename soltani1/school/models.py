from django.db import models
from django.contrib.auth.models import User
import jdatetime

SUBJECTS = "تفکر|فیزیک|هوش مصنوعی|زبان|هندسه|ریاضی|فارسی|عربی|شیمی|نگارش|دینی|جغرافیا|دفاعی (پژوهش)|ورزش".split("|")
MONTHS = "مهر آبان آذر دی بهمن اسفند فروردین اردیبهشت خرداد".split()
TERMS = ["میان‌ترم اول","ترم اول","میان‌ترم دوم","ترم دوم"]
PERIODS = ["مستمر " + month for month in MONTHS] + TERMS
EXAMS = ["آزمون کلاسی"] + ["آزمون " + term for term in TERMS]
ROLES = {"student":"دانش‌آموز","teacher":"معلم","deputy":"معاون","host":"مدیر سامانه"}

def choices(items):
    return [(value,value) for value in items]

def today():
    from django.utils.timezone import localdate
    return jdatetime.date.fromgregorian(date=localdate())

def year():
    now = today()
    return now.year if now.month >= 7 else now.year-1

class Room(models.Model):
    level = models.CharField(max_length=12, choices=choices(["دهم","یازدهم","دوازدهم"]))
    track = models.CharField(max_length=12, choices=choices(["ریاضی","تجربی"]))
    label = models.CharField(max_length=40)
    class Meta:
        unique_together = ("level","track","label")
    def __str__(self):
        return f"{self.level} {self.track} · {self.label}"

class Profile(models.Model):
    user = models.OneToOneField(User,on_delete=models.CASCADE)
    role = models.CharField(max_length=10,choices=list(ROLES.items()))
    room = models.ForeignKey(Room,null=True,blank=True,on_delete=models.PROTECT)
    def __str__(self):
        return self.user.first_name or self.user.username

class Assignment(models.Model):
    teacher = models.ForeignKey(Profile,on_delete=models.PROTECT)
    room = models.ForeignKey(Room,on_delete=models.PROTECT)
    subject = models.CharField(max_length=40,choices=choices(SUBJECTS))
    class Meta:
        unique_together = ("room","subject")
    def __str__(self):
        return f"{self.subject} / {self.room}"

class Grade(models.Model):
    assignment = models.ForeignKey(Assignment,on_delete=models.PROTECT)
    student = models.ForeignKey(Profile,on_delete=models.PROTECT)
    period = models.CharField(max_length=40,choices=choices(PERIODS))
    title = models.CharField(max_length=100)
    score = models.DecimalField(max_digits=4,decimal_places=2,null=True,blank=True)
    absent = models.BooleanField(default=False)
    final = models.BooleanField(default=False)
    year = models.IntegerField(default=year)
    created = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["assignment","student","year","period"],condition=models.Q(final=True),name="one_confirmed_score"),
            models.CheckConstraint(condition=models.Q(absent=True,score__isnull=True) | models.Q(absent=False,score__isnull=False),name="grade_score_or_absence"),
        ]

class Report(models.Model):
    assignment = models.ForeignKey(Assignment,on_delete=models.PROTECT)
    date = models.DateField()
    body = models.TextField()
    homework = models.TextField(blank=True)
    due = models.DateField(null=True,blank=True)

class Exam(models.Model):
    assignment = models.ForeignKey(Assignment,on_delete=models.PROTECT)
    date = models.DateField()
    kind = models.CharField(max_length=40,choices=choices(EXAMS))
    topic = models.CharField(max_length=120)

class Material(models.Model):
    exam = models.ForeignKey(Exam,on_delete=models.CASCADE,related_name="materials")
    file = models.FileField(upload_to="materials/%Y/%m")
    name = models.CharField(max_length=200)

class Incident(models.Model):
    student = models.ForeignKey(Profile,on_delete=models.PROTECT)
    date = models.DateField()
    kind = models.CharField(max_length=30,choices=choices(["غیبت","تأخیر","مورد انضباطی"]))
    body = models.CharField(max_length=300,blank=True)

class Honor(models.Model):
    title = models.CharField(max_length=120)
    body = models.TextField()

class SchoolPhoto(models.Model):
    file = models.FileField(upload_to="school")
    mime = models.CharField(max_length=30)
