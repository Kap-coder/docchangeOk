

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Matiere, Epreuve, Evaluation, GroupeRepetition, FicheAppel, Message

class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'is_student', 'is_teacher', 'is_inspector', 'is_staff')
    list_filter = ('is_student', 'is_teacher', 'is_inspector', 'is_staff')
    search_fields = ('username', 'email')
    
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Informations personnelles', {'fields': ('email',)}),
        ('Permissions', {
            'fields': ('is_active', 'is_staff', 'is_superuser', 
                      'is_student', 'is_teacher', 'is_inspector'),
        }),
        ('Dates importantes', {'fields': ('last_login', 'date_joined')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'password1', 'password2',
                      'is_student', 'is_teacher', 'is_inspector', 'is_staff'),
        }),
    )


@admin.register(Matiere)
class MatiereAdmin(admin.ModelAdmin):
    list_display = ('nom', 'description_short')
    search_fields = ('nom',)
    
    def description_short(self, obj):
        return obj.description[:50] + '...' if len(obj.description) > 50 else obj.description
    description_short.short_description = "Description"

@admin.register(Epreuve)
class EpreuveAdmin(admin.ModelAdmin):
    list_display = ('titre', 'matiere', 'type_epreuve', 'auteur', 'date_publication_short', 'note_moyenne')
    list_filter = ('matiere', 'type_epreuve', 'est_publique')
    search_fields = ('titre', 'classes_cibles')
    date_hierarchy = 'date_publication'
    
    def date_publication_short(self, obj):
        return obj.date_publication.strftime('%d/%m/%Y')
    date_publication_short.short_description = "Publié le"

@admin.register(Evaluation)
class EvaluationAdmin(admin.ModelAdmin):
    list_display = ('epreuve', 'evaluateur', 'note', 'date_evaluation_short')
    list_filter = ('epreuve__matiere',)
    
    def date_evaluation_short(self, obj):
        return obj.date_evaluation.strftime('%d/%m/%Y')
    date_evaluation_short.short_description = "Évalué le"

@admin.register(GroupeRepetition)
class GroupeRepetitionAdmin(admin.ModelAdmin):
    list_display = ('nom', 'matiere', 'createur', 'nombre_membres', 'date_creation_short')
    filter_horizontal = ('membres',)
    
    def nombre_membres(self, obj):
        return obj.membres.count()
    nombre_membres.short_description = "Membres"
    
    def date_creation_short(self, obj):
        return obj.date_creation.strftime('%d/%m/%Y')
    date_creation_short.short_description = "Créé le"

@admin.register(FicheAppel)
class FicheAppelAdmin(admin.ModelAdmin):
    list_display = ('groupe', 'date_seance_short', 'nombre_presents', 'createur')
    filter_horizontal = ('presents',)
    
    def date_seance_short(self, obj):
        return obj.date_seance.strftime('%d/%m/%Y %H:%M')
    date_seance_short.short_description = "Séance du"
    
    def nombre_presents(self, obj):
        return obj.presents.count()
    nombre_presents.short_description = "Présents"

@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('auteur', 'groupe', 'contenu_short', 'date_envoi_short')
    list_filter = ('groupe',)
    
    def contenu_short(self, obj):
        return obj.contenu[:50] + '...' if len(obj.contenu) > 50 else obj.contenu
    contenu_short.short_description = "Message"
    
    def date_envoi_short(self, obj):
        return obj.date_envoi.strftime('%d/%m/%Y %H:%M')
    date_envoi_short.short_description = "Envoyé le"



admin.site.register(User, CustomUserAdmin)