from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import Commentaire, Epreuve, GroupeRepetition, Matiere, Presence, Seance, User, UserProfile

class UserRegisterForm(UserCreationForm):
    email = forms.EmailField()
    user_type = forms.ChoiceField(choices=[
        ('student', 'Élève'),
        ('teacher', 'Professeur'),
        ('inspector', 'Inspecteur'),
    ])

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2', 'user_type']


class CommentaireForm(forms.ModelForm):
    class Meta:
        model = Commentaire
        fields = ['texte']
        widgets = {
            'texte': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'Ajouter un commentaire...'
            }),
        }


class GroupeForm(forms.ModelForm):
    class Meta:
        model = GroupeRepetition
        fields = ['nom', 'matiere', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3})
        }

class SeanceForm(forms.ModelForm):
    class Meta:
        model = Seance
        fields = ['date_debut', 'date_fin', 'lieu', 'objectifs']
        widgets = {
            'date_debut': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'date_fin': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'objectifs': forms.Textarea(attrs={'rows': 3})
        }



class ProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['bio', 'phone', 'avatar']
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 3}),
        }


class PresenceForm(forms.Form):
    def __init__(self, *args, **kwargs):
        seance = kwargs.pop('seance')
        super().__init__(*args, **kwargs)
        
        # Crée un champ booléen pour chaque élève
        for eleve in seance.groupe.membres.filter(is_student=True):
            self.fields[f'eleve_{eleve.id}'] = forms.BooleanField(
                label=f"{eleve.username}",
                required=False,
                initial=Presence.objects.filter(
                    seance=seance,
                    eleve=eleve
                ).first().is_present if Presence.objects.filter(
                    seance=seance,
                    eleve=eleve
                ).exists() else False
            )


class EpreuveForm(forms.ModelForm):
    # Vous pouvez aussi définir des champs manuellement pour plus de contrôle
    classes_cibles = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ex: Terminale C, Première D'
        }),
        help_text="Séparer les classes par des virgules"
    )

    class Meta:
        model = Epreuve
        fields = ['titre', 'matiere', 'type_epreuve', 'fichier', 'corrige', 'classes_cibles', 'est_publique']
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Ajout de classes Bootstrap par défaut
        for field in self.fields:
            if field not in ['est_publique', 'fichier', 'corrige']:
                self.fields[field].widget.attrs.update({'class': 'form-control'})
        
        # Configuration spécifique pour les fichiers
        self.fields['fichier'].widget.attrs.update({
            'accept': '.pdf',
            'required': 'required'
        })
        self.fields['corrige'].widget.attrs.update({'accept': '.pdf'})
        
        # Tri des matières par ordre alphabétique
        self.fields['matiere'].queryset = Matiere.objects.all().order_by('nom')
    
    def clean_fichier(self):
        fichier = self.cleaned_data.get('fichier')
        if fichier:
            if not fichier.name.endswith('.pdf'):
                raise forms.ValidationError("Seuls les fichiers PDF sont acceptés")
            if fichier.size > 10*1024*1024:  # 10MB
                raise forms.ValidationError("La taille du fichier ne doit pas dépasser 10MB")
        return fichier
    
    def clean_corrige(self):
        corrige = self.cleaned_data.get('corrige')
        if corrige:
            if not corrige.name.endswith('.pdf'):
                raise forms.ValidationError("Seuls les fichiers PDF sont acceptés")
            if corrige.size > 10*1024*1024:  # 10MB
                raise forms.ValidationError("La taille du fichier ne doit pas dépasser 10MB")
        return corrige