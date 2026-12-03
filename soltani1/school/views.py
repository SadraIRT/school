from functools import wraps
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render, get_object_or_404
from django.views.decorators.http import require_POST
from .forms import *

NAV = {"home":"داشبورد","grades":"نمرات","reports":"گزارش کلاس","incidents":"غیبت و انضباط","exams":"برنامهٔ آزمون‌ها","cards":"کارنامه","accounts":"مدیریت مدرسه"}
PAGES = {"student":["home","grades","reports","incidents","exams"],"teacher":["home","grades","reports","exams"],"deputy":["home","incidents","cards"],"host":["home","accounts"]}
ICONS = dict(zip(NAV,["▦","≡","▤","◇","◷","▧","⚙"]))

def profile(request):
    return get_object_or_404(Profile,user=request.user)

def page(request, template, key, **context):
    person=profile(request)
    return render(request,template,dict(person=person,role=person.role,role_name=ROLES[person.role],key=key,title=NAV[key],nav=[(item,NAV[item],ICONS[item]) for item in PAGES[person.role]],today=today().togregorian(),sy=year(),ey=year()+1,**context))

def gate(*roles):
    def wrap(view):
        @login_required
        @wraps(view)
        def checked(request,*args,**kw):
            if profile(request).role not in roles:
                raise PermissionDenied
            return view(request,*args,**kw)
        return checked
    return wrap

def entry(request):
    if request.user.is_authenticated:
        return redirect("home")
    error=""
    if request.method=="POST":
        user=authenticate(request,username=digits(request.POST.get("username","").strip()),password=request.POST.get("password",""))
        if user and Profile.objects.filter(user=user).exists():
            login(request,user)
            return redirect("home")
        error="شناسه یا رمز عبور درست نیست."
    return render(request,"entry.html",{"error":error,"photo":SchoolPhoto.objects.exists(),"honors":Honor.objects.order_by("-id")})

@require_POST
def leave(request):
    logout(request)
    return redirect("entry")

def photo(request):
    item=SchoolPhoto.objects.last()
    if not item: raise Http404
    return FileResponse(item.file.open("rb"),content_type=item.mime)

def scoped(person):
    items=Assignment.objects.select_related("room","teacher__user")
    if person.role=="student": return items.filter(room=person.room)
    if person.role=="teacher": return items.filter(teacher=person)
    return items.none()

@login_required
def home(request):
    person=profile(request)
    assignments=scoped(person)
    exams=Exam.objects.filter(assignment__in=assignments,date__gte=today().togregorian()).select_related("assignment").order_by("date","id")
    grades=Grade.objects.filter(assignment__in=assignments,year=year()).select_related("assignment","student__user")
    if person.role=="student": grades=grades.filter(student=person)
    absences=Incident.objects.filter(student=person,kind__in=["غیبت","تأخیر"],date__gte=jdatetime.date(year(),7,1).togregorian(),date__lt=jdatetime.date(year()+1,7,1).togregorian())
    return page(request,"home.html","home",latest=grades.order_by("-created","-pk")[:3],upcoming=exams[:3],exam_count=exams.count(),absence_count=absences.count(),assignments=assignments,room_count=Room.objects.count(),student_count=students().count())

@ gate("host")
def accounts(request):
    formspec=[("room","تعریف کلاس",RoomForm),("student","افزودن دانش‌آموز",StudentForm),("staff","افزودن معلم یا معاون",StaffForm),("assign","واگذاری درس و کلاس",AssignForm),("photo","عکس مدرسه",PhotoForm),("honor","افزودن افتخار",HonorForm)]
    forms=[]
    for action,label,cls in formspec:
        selected=request.method=="POST" and request.POST.get("action")==action
        form=cls(request.POST if selected else None,request.FILES if selected else None,prefix=action)
        if selected and form.is_valid():
            data=form.cleaned_data
            with transaction.atomic():
                if action in ("student","staff"):
                    user=User.objects.create_user(username=data["national_id"],password=data["password"],first_name=data["name"])
                    Profile.objects.create(user=user,role=data.get("role","student"),room=data.get("room"))
                elif action=="photo": SchoolPhoto.objects.create(file=data["photo"],mime=form.mime)
                else: form.save()
            messages.success(request,label+" با موفقیت ثبت شد.")
            return redirect("accounts")
        forms.append((action,label,form))
    return page(request,"accounts.html","accounts",forms=forms,people=Profile.objects.exclude(role="host").select_related("user","room").order_by("-id"),rooms=Room.objects.all(),assignments=Assignment.objects.select_related("teacher__user","room"))

@gate("teacher","student")
def activity(request,key):
    person=profile(request)
    assignments=scoped(person)
    selected=None
    form=None
    if person.role=="teacher":
        aid=request.GET.get("lesson") or request.POST.get("lesson")
        selected=get_object_or_404(assignments,pk=aid) if aid and aid.isdecimal() else assignments.first()
        if request.method=="POST" and (not selected or str(selected.pk)!=request.POST.get("lesson")):
            raise PermissionDenied
        if selected:
            cls={"grades":GradeForm,"reports":ReportForm,"exams":ExamForm}[key]
            form=cls(request.POST if request.method=="POST" else None,request.FILES if request.method=="POST" else None,**({"assignment":selected} if key=="grades" else {}))
            if request.method=="POST" and form.is_valid():
                data=form.cleaned_data.copy()
                with transaction.atomic():
                    if key=="grades":
                        if data["final"]:
                            criteria=dict(assignment=selected,student=data["student"],period=data["period"],year=year(),final=True)
                            if data["period"] in ("ترم اول","ترم دوم"):
                                Grade.objects.filter(**criteria).exclude(title=data["title"]).update(final=False)
                            Grade.objects.update_or_create(**criteria,defaults={"score":data["score"],"title":data["title"],"absent":data["absent"]})
                        else: Grade.objects.create(assignment=selected,**data)
                    elif key=="reports": Report.objects.create(assignment=selected,**data)
                    else:
                        files=data.pop("files")
                        exam=Exam.objects.create(assignment=selected,**data)
                        for file in files: Material.objects.create(exam=exam,file=file,name=file.name)
                messages.success(request,"ثبت شد.")
                return redirect(request.path+"?lesson="+str(selected.pk))
    elif request.method=="POST": raise PermissionDenied
    scope=assignments.filter(pk=selected.pk) if selected else assignments
    period=request.GET.get("period","")
    if key=="grades":
        rows=Grade.objects.filter(assignment__in=scope,year=year()).select_related("assignment","student__user").order_by("-created","-pk")
        if person.role=="student": rows=rows.filter(student=person)
        if period in PERIODS: rows=rows.filter(period=period)
    elif key=="reports":
        rows=Report.objects.filter(assignment__in=scope).select_related("assignment").order_by("-date","-pk")
    else:
        rows=Exam.objects.filter(assignment__in=scope).select_related("assignment").prefetch_related("materials").order_by("date","pk")
        if person.role=="student": rows=rows.filter(date__gte=today().togregorian())
    return page(request,"activity.html",key,assignments=assignments,selected=selected,form=form,rows=rows,periods=PERIODS,period=period)

@gate("teacher","student")
def material(request,pk):
    item=get_object_or_404(Material,pk=pk,exam__assignment__in=scoped(profile(request)))
    return FileResponse(item.file.open("rb"),as_attachment=True,filename=item.name)

@gate("deputy","student")
def incidents(request):
    person=profile(request)
    form=None
    rows=Incident.objects.select_related("student__user","student__room").order_by("-date","-pk")
    if person.role=="student":
        if request.method=="POST": raise PermissionDenied
        rows=rows.filter(student=person)
    else:
        form=IncidentForm(request.POST if request.method=="POST" else None)
        if request.method=="POST" and form.is_valid():
            Incident.objects.create(**form.cleaned_data)
            messages.success(request,"در پروندهٔ دانش‌آموز ثبت شد.")
            return redirect("incidents")
    return page(request,"activity.html","incidents",form=form,rows=rows)

@gate("deputy")
def cards(request):
    student=None
    rows=[]
    ready=False
    period=request.GET.get("period",PERIODS[0])
    if period not in PERIODS: raise Http404
    sid=request.GET.get("student","")
    if sid:
        if not sid.isdecimal(): raise Http404
        student=get_object_or_404(students(),pk=sid)
        confirmed={grade.assignment_id:grade for grade in Grade.objects.filter(student=student,period=period,year=year(),final=True)}
        rows=[(lesson,confirmed.get(lesson.pk)) for lesson in Assignment.objects.filter(room=student.room).order_by("id")]
        ready=bool(rows) and all(grade for lesson,grade in rows)
    if "print" in request.GET and not ready: raise PermissionDenied
    return page(request,"cards.html","cards",students=students(),student=student,periods=PERIODS,period=period,rows=rows,ready=ready,printing="print" in request.GET)
