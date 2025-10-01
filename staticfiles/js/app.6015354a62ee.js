
// Navigation entre sections
document.querySelectorAll('.nav-item').forEach(item => {
    item.addEventListener('click', function(e) {
        e.preventDefault();
        
        // Désactive tous les onglets
        document.querySelectorAll('.nav-item').forEach(nav => {
            nav.classList.remove('active');
        });
        
        // Active l'onglet courant
        this.classList.add('active');
        
        // Cache toutes les sections
        document.querySelectorAll('.content-section').forEach(section => {
            section.style.display = 'none';
        });
        
        // Affiche la section correspondante
        const target = this.getAttribute('href');
        document.querySelector(target).style.display = 'block';
    });
});

// Simule le chargement dynamique
document.addEventListener('DOMContentLoaded', function() {
    // Ici on pourrait charger des données via AJAX plus tard
    console.log("App ready!");
});

// Gestion de l'évaluation
function showRatingForm() {
    document.getElementById('ratingForm').style.display = 'flex';
    
    // Gestion des étoiles
    const stars = document.querySelectorAll('.star');
    stars.forEach(star => {
        star.addEventListener('click', function() {
            const value = this.getAttribute('data-value');
            stars.forEach(s => s.classList.remove('active'));
            
            for (let i = 0; i < value; i++) {
                stars[i].classList.add('active');
            }
        });
    });
}

// Fermer le modal en cliquant à l'extérieur
document.getElementById('ratingForm').addEventListener('click', function(e) {
    if (e.target === this) {
        this.style.display = 'none';
    }
});