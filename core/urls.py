from django.urls import path
from django.conf.urls.static import static
from django.conf import settings
from . import views

from django.conf.urls.static import static


app_name = 'core'

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    path('epreuve/<int:pk>/', views.epreuve_detail, name='epreuve_detail'),
    path('epreuve/<int:pk>/comment/', views.add_comment, name='add_comment'),
    path('epreuve/<int:pk>/comments/', views.get_comments, name='get_comments'),
    path('epreuves/<int:pk>/delete/', views.epreuve_delete, name='epreuve_delete'),
    path('epreuves/new/', views.epreuve_create, name='epreuve_create'),

    path('groupes/', views.groupes_list, name='groupes_list'),
    path('groupes/create/', views.groupe_create, name='groupe_create'),
    path('groupes/<int:pk>/', views.groupe_detail, name='groupe_detail'),
    path('groupes/<int:pk>/join/', views.groupe_join, name='groupe_join'),
    path('groupes/<int:pk>/leave/', views.groupe_leave, name='groupe_leave'),

    path('groupes/<int:pk>/add_seance/', views.add_seance, name='add_seance'),
    path('seance/<int:pk>/delete/', views.delete_seance, name='delete_seance'),
    path('seance/<int:pk>/edit/', views.edit_seance, name='edit_seance'),


     path('profil/', views.profile, name='profile'),

     path('seance/<int:seance_id>/presence/', views.gestion_presence, name='gestion_presence'),

     path('groupes/<int:pk>/chat/', views.group_chat, name='group_chat'),

     path('notifications/', views.notifications, name='notifications'),
    path('notifications/<int:pk>/mark-as-read/', views.mark_as_read, name='mark_as_read'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)