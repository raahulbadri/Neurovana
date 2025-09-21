from django.urls import path
from . import views

urlpatterns = [
    path('vitals/', views.get_vitals, name='get_vitals'),
    path('recommendations/', views.get_recommendations, name='get_recommendations'),
    path('chat/', views.chat_with_ai, name='chat_with_ai'),
    path('persona/', views.update_persona, name='update_persona'),
]