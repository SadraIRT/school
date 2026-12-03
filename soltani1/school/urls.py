from django.urls import path
from django.views.static import serve
from . import views
from .settings import BASE
urlpatterns=[
    path("",views.entry,name="entry"),path("logout/",views.leave,name="logout"),
    path("home/",views.home,name="home"),path("accounts/",views.accounts,name="accounts"),
    path("school-photo/",views.photo,name="photo"),path("material/<int:pk>/",views.material,name="material"),
    path("incidents/",views.incidents,name="incidents"),path("cards/",views.cards,name="cards"),
    *[path(key+"/",views.activity,{"key":key},name=key) for key in ("grades","reports","exams")],
    path("assets/<str:path>",serve,{"document_root":BASE/"assets"})]
