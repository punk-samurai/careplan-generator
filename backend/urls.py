from django.urls import path
from .views import OrderView, OrderDetailView

urlpatterns = [
    path('api/orders/', OrderView.as_view()),
    path('api/orders/<str:order_id>/', OrderDetailView.as_view()),
]
