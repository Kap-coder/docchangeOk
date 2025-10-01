from django.utils import timezone
from pdf2image import convert_from_bytes
from django.core.files.uploadedfile import InMemoryUploadedFile
from django.views.decorators.http import require_GET
import io
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q

from .notifications import send_real_time_notification

from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from .forms import CommentaireForm, EpreuveForm, GroupeForm, PresenceForm, ProfileForm, SeanceForm, UserRegisterForm
from .models import Commentaire, Epreuve, GroupeRepetition, Notification, Presence, Seance, User, Matiere, Message, UserProfile

def register(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            
            # Définition du rôle selon le choix
            user_type = form.cleaned_data.get('user_type')
            if user_type == 'student':
                user.is_student = True
            elif user_type == 'teacher':
                user.is_teacher = True
            elif user_type == 'inspector':
                user.is_inspector = True
            
            user.save()
            login(request, user)
            return redirect('home')  # Nous créerons cette vue plus tard
    else:
        form = UserRegisterForm()
    return render(request, 'core/register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            return redirect('core:home')
        else:
            # Gérer l'erreur de connexion
            return render(request, 'core/login.html', {'error': 'Identifiants invalides'})
    
    return render(request, 'core/login.html')

def logout_view(request):
    logout(request)
    return redirect('core:login')



def home(request):
    if not request.user.is_authenticated:
        return redirect('core:login')
    
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Profil mis à jour !")
            # Redirige vers la même page avec le hash #profil
            return redirect(request.path + '#profil')
    else:
        form = ProfileForm(instance=profile)
    
    context = {
        'recent_epreuves': Epreuve.objects.filter(est_publique=True).order_by('-date_publication'),
        'matieres': Matiere.objects.all(),
        'form': ProfileForm(instance=request.user.profile),
        'user_epreuves': Epreuve.objects.filter(auteur=request.user),
        'user_groupes': GroupeRepetition.objects.filter(createur=request.user),  # Seuls les groupes créés
        'user_epreuves_count': Epreuve.objects.filter(auteur=request.user).count(),
        'user_groupes_count': GroupeRepetition.objects.filter(createur=request.user).count(),
    }
    return render(request, 'core/home.html', context)

@login_required
def epreuve_create(request):
    if request.method == 'POST':
        form = EpreuveForm(request.POST, request.FILES)
        if form.is_valid():
            epreuve = form.save(commit=False)
            epreuve.auteur = request.user
            epreuve.save()
            return redirect('core:home#epreuves')
    else:
        form = EpreuveForm()
    
    return render(request, 'core/epreuve_form.html', {'form': form})

def epreuve_detail(request, pk):
    epreuve = get_object_or_404(Epreuve, pk=pk)
    commentaires = epreuve.commentaires.all()

    epreuve.vues += 1
    epreuve.save()
    
    if request.method == 'POST':
        form = CommentaireForm(request.POST)
        if form.is_valid():
            commentaire = form.save(commit=False)
            commentaire.epreuve = epreuve
            commentaire.auteur = request.user
            commentaire.save()
            return redirect('core:epreuve_detail', pk=epreuve.pk)
    else:
        form = CommentaireForm()
    
    context = {
        'epreuve': epreuve,
        'commentaires': commentaires,
        'form': form,
    }
    return render(request, 'core/epreuve_detail.html', context)

@login_required
def epreuve_delete(request, pk):
    epreuve = get_object_or_404(Epreuve, pk=pk)
    
    # Vérification que l'utilisateur est bien l'auteur
    if request.user != epreuve.auteur:
        return HttpResponseForbidden()
    
    if request.method == 'POST':
        epreuve.delete()
        messages.success(request, "Épreuve supprimée avec succès")
        return redirect('core:home#profil')
    
    return render(request, 'core/confirm_delete.html', {'object': epreuve})


@login_required
def groupe_delete(request, pk):
    groupe = get_object_or_404(GroupeRepetition, pk=pk)
    
    # Vérification que l'utilisateur est bien le créateur
    if request.user != groupe.createur:
        return HttpResponseForbidden()
    
    if request.method == 'POST':
        groupe.delete()
        messages.success(request, "Groupe supprimé avec succès")
        return redirect('core:home#profil')
    
    return render(request, 'core/confirm_delete.html', {'object': groupe})


def add_comment(request, pk):
    epreuve = get_object_or_404(Epreuve, pk=pk)
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        form = CommentaireForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.epreuve = epreuve
            comment.auteur = request.user
            comment.save()
            return JsonResponse({'success': True})
    return JsonResponse({'success': False}, status=400)

@require_GET
def get_comments(request, pk):
    epreuve = get_object_or_404(Epreuve, pk=pk)
    comments = epreuve.commentaires.all().order_by('-date_creation')
    return render(request, 'core/comments_partial.html', {
        'comments': comments
    })


@login_required
def groupes_list(request):
    # Groupes où l'user est membre
    mes_groupes = request.user.groupes_repetition.filter(est_actif=True)
    
    # Autres groupes publics
    autres_groupes = GroupeRepetition.objects.filter(
        est_actif=True
    ).exclude(
        Q(membres=request.user) | Q(createur=request.user)
    ).distinct()
    
    return render(request, 'core/groupes_list.html', {
        'mes_groupes': mes_groupes,
        'autres_groupes': autres_groupes
    })

@login_required
def groupe_create(request):
    if request.method == 'POST':
        form = GroupeForm(request.POST)
        if form.is_valid():
            groupe = form.save(commit=False)
            groupe.createur = request.user
            groupe.save()
            groupe.membres.add(request.user)  # Le créateur est automatiquement membre
            return redirect('core:groupe_detail', pk=groupe.pk)
    else:
        form = GroupeForm()
    
    return render(request, 'core/groupe_form.html', {'form': form})

def groupe_detail(request, pk):
    groupe = get_object_or_404(
        GroupeRepetition.objects
            .prefetch_related('membres')
            .prefetch_related('seances__presences__eleve'), 
        pk=pk
    )
    est_animateur = request.user in [groupe.createur] + list(groupe.seances.values_list('animateur', flat=True))
    
    # Séances futures avec nombre de présents précalculé
    seances_futures = groupe.seances.filter(date_debut__gte=timezone.now()).order_by('date_debut')
    for seance in seances_futures:
        seance.presents_count = seance.presences.filter(is_present=True).count()
        seance.presents_list = seance.presences.filter(is_present=True).select_related('eleve')
    
    # Séances passées avec nombre de présents précalculé
    seances_passees = groupe.seances.filter(date_debut__lt=timezone.now()).order_by('-date_debut')
    for seance in seances_passees:
        seance.presents_count = seance.presences.filter(is_present=True).count()
        seance.presents_list = seance.presences.filter(is_present=True).select_related('eleve')
    
    return render(request, 'core/groupe_detail.html', {
        'groupe': groupe,
        'est_membre': request.user in groupe.membres.all(),
        'est_animateur': est_animateur,
        'seances': seances_futures,
        'seances_passees': seances_passees
    })


@login_required
def groupe_join(request, pk):
    groupe = get_object_or_404(GroupeRepetition, pk=pk)
    
    if request.method == 'POST':
        # Vérifie si l'utilisateur n'est pas déjà membre
        if not groupe.membres.filter(id=request.user.id).exists():
            groupe.membres.add(request.user)
            messages.success(request, f"Vous avez rejoint le groupe {groupe.nom}")
        else:
            messages.warning(request, "Vous êtes déjà membre de ce groupe")
    
    return redirect('core:groupe_detail', pk=groupe.pk)

@login_required
def groupe_leave(request, pk):
    groupe = get_object_or_404(GroupeRepetition, pk=pk)
    
    if request.method == 'POST':
        # Vérifie si l'utilisateur est membre
        if groupe.membres.filter(id=request.user.id).exists():
            groupe.membres.remove(request.user)
            messages.success(request, f"Vous avez quitté le groupe {groupe.nom}")
        else:
            messages.warning(request, "Vous n'êtes pas membre de ce groupe")
    
    return redirect('core:groupes_list')


@login_required
def add_seance(request, pk):
    groupe = get_object_or_404(GroupeRepetition, pk=pk)
    
    # Vérification des permissions
    if request.user != groupe.createur:
        messages.error(request, "Seul le créateur peut ajouter des séances")
        return redirect('core:groupe_detail', pk=pk)
    
    if request.method == 'POST':
        form = SeanceForm(request.POST)
        if form.is_valid():
            seance = form.save(commit=False)
            for member in groupe.membres.exclude(id=request.user.id):
                Notification.objects.create(
                    user=member,
                    groupe=groupe,
                    message=f"Nouvelle séance le {seance.date_debut}",
                    notification_type='seance'
                )
            send_real_time_notification(
                member,
                f"Nouvelle séance programmée dans {groupe.nom}",
                'seance'
            )
            
            # Validation des dates
            if seance.date_debut >= seance.date_fin:
                messages.error(request, "La date de fin doit être après la date de début")
            elif seance.date_debut < timezone.now():
                messages.error(request, "La séance ne peut pas être dans le passé")
            else:
                seance.groupe = groupe
                seance.animateur = request.user
                seance.save()
                messages.success(request, "Séance ajoutée avec succès")
                return redirect('core:groupe_detail', pk=pk)
    else:
        form = SeanceForm()
    
    return render(request, 'core/seance_form.html', {
        'form': form,
        'groupe': groupe
    })


@login_required
def group_chat(request, pk):
    groupe = get_object_or_404(GroupeRepetition, pk=pk)
    
    # Vérifier que l'utilisateur est membre du groupe
    if not groupe.membres.filter(id=request.user.id).exists():
        return HttpResponseForbidden("Vous devez être membre pour accéder au chat")
    
    messages = groupe.messages.all().order_by('-date')[:50]
    
    return render(request, 'core/group_chat.html', {
        'groupe': groupe,
        'messages': messages
    })


@login_required
def delete_seance(request, pk):
    seance = get_object_or_404(Seance, pk=pk)
    
    # Vérification des permissions
    if request.user not in [seance.groupe.createur, seance.animateur]:
        return HttpResponseForbidden()
    
    if request.method == 'POST':
        groupe_pk = seance.groupe.pk
        seance.delete()
        messages.success(request, "Séance supprimée avec succès")
        return redirect('core:groupe_detail', pk=groupe_pk)
    
    return render(request, 'core/confirm_delete.html', {'object': seance})


@login_required
def edit_seance(request, pk):
    seance = get_object_or_404(Seance.objects.select_related('groupe'), pk=pk)  # Important: select_related
    
    if request.user not in [seance.groupe.createur, seance.animateur]:
        return HttpResponseForbidden()
    
    if request.method == 'POST':
        form = SeanceForm(request.POST, instance=seance)
        if form.is_valid():
            form.save()
            messages.success(request, "Séance modifiée avec succès")
            return redirect('core:groupe_detail', pk=seance.groupe.pk)  # On utilise seance.groupe.pk
    else:
        form = SeanceForm(instance=seance)
    
    return render(request, 'core/seance_form.html', {
        'form': form,
        'groupe': seance.groupe,  # On passe le groupe au template
        'editing': True
    })



@login_required
def profile(request):
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Profil mis à jour !")
            return redirect('profile')
    else:
        form = ProfileForm(instance=profile)
    
    context = {
        'form': form,
        'user_epreuves': Epreuve.objects.filter(auteur=request.user)[:5],
        'user_groupes': request.user.groupes_repetition.all()[:5]
    }
    return render(request, 'core/profile.html', context)




@login_required
def gestion_presence(request, seance_id):
    seance = get_object_or_404(Seance, pk=seance_id)
    
    # Vérification des permissions
    if request.user not in [seance.groupe.createur, seance.animateur]:
        return HttpResponseForbidden()

    if request.method == 'POST':
        form = PresenceForm(request.POST, seance=seance)
        if form.is_valid():
            for field_name, is_present in form.cleaned_data.items():
                if field_name.startswith('eleve_'):
                    eleve_id = int(field_name.split('_')[1])
                    Presence.objects.update_or_create(
                        seance=seance,
                        eleve_id=eleve_id,
                        defaults={'is_present': is_present}
                    )
            messages.success(request, "Présences enregistrées !")
            return redirect('core:gestion_presence', seance_id=seance.id)
    else:
        form = PresenceForm(seance=seance)

    return render(request, 'core/gestion_presence.html', {
        'seance': seance,
        'form': form
    })



@login_required
def notifications(request):
    notifications = request.user.notifications.select_related('groupe').order_by('-created_at')
    return render(request, 'core/notifications.html', {
        'notifications': notifications,
        'unread_count': request.user.notifications.filter(is_read=False).count()
    })

@login_required
def mark_as_read(request, pk):
    notification = get_object_or_404(Notification, pk=pk, user=request.user)
    notification.is_read = True
    notification.save()
    
    # Mettre à jour le cache du middleware
    if 'unread_count' in request.session:
        request.session['unread_count'] = max(0, request.session['unread_count'] - 1)
    
    return JsonResponse({'status': 'success'})