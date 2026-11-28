from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("polling-unit/", views.polling_unit_result, name="polling_unit"),
    path("lga-result/", views.lga_result, name="lga_result"),
    path("new-polling-unit/", views.new_polling_unit, name="new_polling_unit"),
    path("api/wards/", views.api_wards, name="api_wards"),
    path("api/units/", views.api_units, name="api_units"),
]
