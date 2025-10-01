from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from pdf2image import convert_from_bytes
from django.core.files.uploadedfile import InMemoryUploadedFile
import io
from django.contrib.sessions.models import Session
from django.conf import settings

def generate_thumbnail(pdf_file):
    images = convert_from_bytes(pdf_file.read(), first_page=1, last_page=1, size=(200, None))
    thumb_io = io.BytesIO()
    images[0].save(thumb_io, format='JPEG', quality=85)
    return InMemoryUploadedFile(thumb_io, None, 'thumb.jpg', 'image/jpeg', thumb_io.getbuffer().nbytes, None)



class User(AbstractUser):
    is_student = models.BooleanField(default=False)
    is_teacher = models.BooleanField(default=False)
    is_inspector = models.BooleanField(default=False)
    
    def __str__(self):
        return self.username

class Matiere(models.Model):
    nom = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    couleur = models.CharField(max_length=7, default='#3498db')  # Code couleur hex
    
    class Meta:
        verbose_name = "Matière"
        verbose_name_plural = "Matières"
        ordering = ['nom']
    
    def __str__(self):
        return self.nom

class Epreuve(models.Model):
    TYPE_CHOICES = [
        ('cc', 'Contrôle Continu'),
        ('exam', 'Examen'),
        ('tp', 'Travail Pratique'),
    ]
    
    vues = models.PositiveIntegerField(default=0)
    titre = models.CharField(max_length=200)
    matiere = models.ForeignKey(Matiere, on_delete=models.CASCADE, related_name='epreuves')
    fichier = models.FileField(upload_to='epreuves/')
    corrige = models.FileField(upload_to='corriges/', null=True, blank=True)
    type_epreuve = models.CharField(max_length=10, choices=TYPE_CHOICES, default='cc')
    date_publication = models.DateTimeField(auto_now_add=True)
    auteur = models.ForeignKey(User, on_delete=models.CASCADE, related_name='epreuves_uploaded')
    note_moyenne = models.FloatField(default=0, validators=[MinValueValidator(0), MaxValueValidator(20)])
    est_publique = models.BooleanField(default=True)
    classes_cibles = models.CharField(max_length=100, blank=True, help_text="Séparer les classes par des virgules (ex: Terminale C, Première D)")

    thumbnail = models.ImageField(upload_to='thumbnails/', null=True, blank=True)

    def save(self, *args, **kwargs):
        if self.fichier and not self.thumbnail:
            try:
                self.thumbnail = generate_thumbnail(self.fichier)
            except:
                pass
        super().save(*args, **kwargs)
    
    class Meta:
        verbose_name = "Épreuve"
        verbose_name_plural = "Épreuves"
        ordering = ['-date_publication']
    
    def __str__(self):
        return f"{self.titre} ({self.matiere.nom})"
    
class EpreuveView(models.Model):
    epreuve = models.ForeignKey('Epreuve', on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    session = models.CharField(max_length=40, blank=True)
    viewed_on = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [['epreuve', 'user'], ['epreuve', 'session']]

class Evaluation(models.Model):
    epreuve = models.ForeignKey(Epreuve, on_delete=models.CASCADE, related_name='evaluations')
    evaluateur = models.ForeignKey(User, on_delete=models.CASCADE, related_name='evaluations_donnees')
    note = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(20)])
    commentaire = models.TextField(blank=True)
    date_evaluation = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('epreuve', 'evaluateur')  # Un user ne peut évaluer qu'une fois
        verbose_name = "Évaluation"
        ordering = ['-date_evaluation']
    
    def __str__(self):
        return f"Evaluation de {self.epreuve} par {self.evaluateur}"

class GroupeRepetition(models.Model):
    nom = models.CharField(max_length=100)
    matiere = models.ForeignKey(Matiere, on_delete=models.CASCADE, related_name='groupes_repetition')
    createur = models.ForeignKey(User, on_delete=models.CASCADE, related_name='groupes_crees')
    membres = models.ManyToManyField(User, related_name='groupes_repetition', blank=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    description = models.TextField(blank=True)
    est_actif = models.BooleanField(default=True)
    
    class Meta:
        verbose_name = "Groupe de répétition"
        verbose_name_plural = "Groupes de répétition"
        ordering = ['-date_creation']
    
    def __str__(self):
        return f"{self.nom} ({self.matiere.nom})"

class FicheAppel(models.Model):
    groupe = models.ForeignKey(GroupeRepetition, on_delete=models.CASCADE, related_name='fiches_appel')
    date_seance = models.DateTimeField()
    presents = models.ManyToManyField(User, related_name='presences')
    createur = models.ForeignKey(User, on_delete=models.CASCADE, related_name='fiches_appel_crees')
    commentaire = models.TextField(blank=True)
    
    class Meta:
        verbose_name = "Fiche d'appel"
        verbose_name_plural = "Fiches d'appel"
        ordering = ['-date_seance']
    
    def __str__(self):
        return f"Appel du {self.date_seance.strftime('%d/%m/%Y')} pour {self.groupe}"

class Message(models.Model):
    groupe = models.ForeignKey(GroupeRepetition, on_delete=models.CASCADE, related_name='messages')
    auteur = models.ForeignKey(User, on_delete=models.CASCADE)
    contenu = models.TextField()
    date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['date']
    
    def __str__(self):
        return f"Message de {self.auteur} dans {self.groupe}"

    

class Commentaire(models.Model):
    epreuve = models.ForeignKey(Epreuve, on_delete=models.CASCADE, related_name='commentaires')
    auteur = models.ForeignKey(User, on_delete=models.CASCADE)
    texte = models.TextField()
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_creation']


class Seance(models.Model):
    """Pour planifier les séances"""
    groupe = models.ForeignKey(
        GroupeRepetition, 
        on_delete=models.CASCADE, 
        related_name='seances'  # Ceci est crucial
    )
    date_debut = models.DateTimeField()
    date_fin = models.DateTimeField()
    lieu = models.CharField(max_length=100)
    animateur = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    objectifs = models.TextField(blank=True)
    
    class Meta:
        ordering = ['date_debut']
        verbose_name = "Séance"


class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    groupe = models.ForeignKey(GroupeRepetition, on_delete=models.CASCADE, null=True, blank=True)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    notification_type = models.CharField(max_length=20, choices=[
        ('message', 'Nouveau message'),
        ('seance', 'Séance programmée'),
        ('epreuve', 'Nouvelle épreuve'),
        ('groupe', 'Mise à jour groupe')
    ])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_read']),
        ]

    def __str__(self):
        return f"Notification pour {self.user.username}"


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    bio = models.TextField(blank=True, max_length=500)
    phone = models.CharField(max_length=20, blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True)
    
    def __str__(self):
        return f"Profil de {self.user.username}"
    


class Presence(models.Model):
    seance = models.ForeignKey(Seance, on_delete=models.CASCADE, related_name='presences')
    eleve = models.ForeignKey(User, on_delete=models.CASCADE)
    is_present = models.BooleanField(default=False)
    date_modified = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('seance', 'eleve')
        verbose_name = "Présence"
        verbose_name_plural = "Présences"