# SmartShop

Application e-commerce de d?monstration en Flask et SQLite, con?ue comme base saine pour la revue de code. Les produits, prix et comptes sont fictifs. Les commandes sont simul?es : aucun paiement ni livraison ne sont effectu?s.

## Lancement sous Windows (PowerShell)

Python 3.10 est requis. Depuis ce dossier :

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Ouvrir 
. Si PowerShell bloque l'activation, utiliser ` .\.venv\Scripts\python.exe -m pip install -r requirements.txt` puis ` .\.venv\Scripts\python.exe app.py` sans activer l'environnement.

Au premier d?marrage, la base et six produits sont cr??s automatiquement dans `instance/`. Un compte administrateur `admin@smartshop.local` est cr?? avec un mot de passe al?atoire affich? **une seule fois dans le terminal**. Conservez-le pour acc?der au tableau de bord. Pour recommencer avec de nouvelles donn?es de d?monstration, arr?ter l'application puis supprimer `instance/smartshop.sqlite` ; une nouvelle base et un nouveau mot de passe seront cr??s au d?marrage suivant. Les clients peuvent cr?er leur propre compte depuis l'interface.

## Tests

```powershell
python -m pytest -q
```

Les tests utilisent chacun une base temporaire ind?pendante.

## Fonctionnement

- Le catalogue propose une recherche par nom ou description et un filtre par cat?gorie.
- Le panier est conserv? dans la session sign?e ; il reste pr?sent apr?s connexion. La quantit? z?ro retire un article.
- Une remise de 10 % s'applique au panier d?s 2 000 DH avant remise. Les montants sont calcul?s en centimes entiers.
- La confirmation v?rifie ? nouveau les stocks et enregistre la commande, ses lignes et les quantit?s dans une transaction SQLite. L'historique est limit? au propri?taire ; l'administrateur consulte les commandes et modifie les stocks.
- Les mots de passe sont hach?s, les requ?tes SQL sont param?tr?es et les formulaires POST sont prot?g?s contre les requ?tes intersites. Une cl? de session al?atoire est cr??e dans `instance/secret.key`, ou peut ?tre fournie via `SMARTSHOP_SECRET_KEY`.

## Structure

`smartshop/routes.py` g?re les requ?tes, `services.py` les r?gles m?tier, `repositories.py` les acc?s de lecture, `models.py` les valeurs m?tier, `db.py` et `schema.sql` la persistance. Les vues et styles se trouvent dans `templates/` et `static/` ; `tests/` contient les tests.

Le serveur Flask int?gr? convient au d?veloppement local. Pour un d?ploiement r?el, utiliser un serveur WSGI adapt? derri?re HTTPS, configurer une cl? persistante et un cookie s?curis?, et compl?ter notamment la gestion des comptes, les paiements et la livraison. Les polices Google sont facultatives : des polices syst?me prennent le relais hors ligne.
