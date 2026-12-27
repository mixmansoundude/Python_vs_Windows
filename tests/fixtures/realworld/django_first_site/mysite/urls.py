from django.http import HttpResponse
from django.urls import path


def index(request):
    return HttpResponse("My first page")


urlpatterns = [path("", index)]
