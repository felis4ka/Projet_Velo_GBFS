## Présentation du projet


Le projet "Vélo" est un outil en ligne de commande développé en Python permettant de consulter et d'analyser les données du réseau de vélos en libre-service **V'Lille**.


Le projet utilise les données ouvertes GBFS publiées par Ilévia.


L'application permet faire les commandes suivantes:


- Consulter l'état du réseau et des stations en temps réel.
- Rechercher et consulter des stations.
- Gérer une liste de stations favorites.
- Détecter les stations vides, pleines ou hors service.
- Afficher un tableau de bord actualisé automatiquement.
- Enregistrer l'évolution du réseau.
- Consulter et analyser les données historiques.


## Prérequis


Avant d'installer le projet, vous devez disposer de :


- Python version 3 ou supérieur.
- uv pour gérer l'environnement et les dépendances.
- Git pour récupérer le dépôt.


### Installer uv


**Linux / macOS :**


```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```


**Windows (PowerShell) :**


```powershell
winget install --id=astral-sh.uv -e
```


Vérifier l'installation :


```bash
uv --version
```


## Installation du projet


### Récupérer le dépôt


```bash
git clone https://github.com/felis4ka/Projet_Velo_GBFS.git
```


Entrer dans le dossier du projet :


```bash
cd C:\VELO\Projet_Velo_GBFS
```


### Installer le projet


```bash
uv sync
```


Pour installer la commande Vélo sur votre machine :


```bash
uv tool install .
```


Vous pouvez ensuite utiliser directement la commande 'velo' dans votre terminal.


Vous pouvez utiliser la commande 'velo' --help pour connaître les commandes disponibles


```bash
uv run velo --help
```


## Initialisation


Lors de la première utilisation, exécuter :


```bash
velo init
```


Cette commande permet de :


- Créer le fichier de configuration `config.yaml`.
- Créer le dossier destiné aux données.
- Télécharger les premières informations du réseau V'Lille.
- Vérifier la connexion à l'API GBFS.


Pour forcer sa recréation :


```bash
velo init --force
```


Ensuite, actualiser les informations du réseau :


```bash
velo refresh
```


## Utilisation des commandes


### velo status


```bash
velo status
```


Affiche un résumé du réseau en temps réel :


- Nombre de stations en service et hors service.
- Nombre de stations vides et pleines.
- Nombre total de vélos disponibles.
- Nombre total de places libres.
- Taux de remplissage du réseau.


### velo station


Rechercher une station par son nom :


```bash
velo station search gare
```


Afficher toutes les stations :


```bash
velo station list
```


### velo favorites


Afficher les stations favorites :


```bash
velo favorites
```


Ajouter une station :


```bash
velo favorites add <ID>
```


Retirer une station :


```bash
velo favorites remove <ID>
```


Le nombre de favoris est limité à 10 stations.


### alerts


Afficher les alertes du réseau :


```bash
velo alerts
```


Modifier temporairement le seuil de vélos disponibles :


```bash
velo alerts --low-bikes 5
```


Modifier temporairement le seuil de places libres :


```bash
velo alerts --low-docks 5
```


Les alertes sont classées en trois catégories :


- Stations hors service.
- Stations vides ou presque vides.
- Stations pleines ou presque pleines.


### dashboard


```bash
velo dashboard
```


Afficher un tableau de bord actualisé automatiquement.


Modifier l'intervalle de rafraîchissement :


```bash
velo dashboard --refresh 120
```


Pour quitter le tableau de bord, utiliser `Ctrl+C`.


### collect


Lancer une collecte :


```bash
velo collect
```


Définir l'intervalle entre deux relevés :


```bash
velo collect --interval 120
```


Lancer une collecte pendant une durée définie :


```bash
velo collect --duration 3h
```


Définir une date et une heure de fin :


```bash
velo collect --until "2026-12-10 18:00"
```


Effectuer un seul relevé :


```bash
velo collect --once
```


Les relevés sont enregistrés dans des fichiers CSV, un fichier par jour.


### history


Afficher les périodes de collecte disponibles :


```bash
velo history
```


Filtrer l'historique par date :


```bash
velo history --from 2026-12-01 --to 2026-12-10
```


### query


Analyser les données historiques :


```bash
velo query --metric avg_bikes
```


Métriques disponibles :


| Métrique | Description |
|---|---|
| `avg_bikes` | Nombre moyen de vélos disponibles |
| `avg_docks` | Nombre moyen de places libres |
| `empty_rate` | Proportion des relevés où une station est vide |
| `full_rate` | Proportion des relevés où une station est pleine |


Exemples de requêtes :


Analyser les stations par moyenne de vélos :


```bash
velo query --metric avg_bikes --by station
```


Analyser les stations les plus souvent vides :


```bash
velo query --metric empty_rate --by station --top 5
```


Analyser uniquement les jours de semaine :


```bash
velo query --metric avg_bikes --days weekdays
```


Analyser une plage horaire :


```bash
velo query --metric avg_bikes --hours 7-9
```


Analyser une station particulière :


```bash
velo query --metric avg_bikes --station <ID>
```


## Explication du fichier de configuration "config.yaml"


Le fichier `config.yaml` est créé automatiquement lors de l'exécution de `velo init`.


Il permet de modifier les paramètres du programme.


Exemple de configuration :


```yaml
network:
  name: "V'Lille"
  gbfs_url: "https://media.ilevia.fr/opendata/gbfs.json"


data:
  folder: "<DOSSIER_DES_DONNEES>"


refresh:
  max_age_days: 7


collect:
  interval_seconds: 120


alerts:
  low_bikes: 2
  low_docks: 2


dashboard:
  refresh_seconds: 60


logging:
  level: INFO
```


Les options définies directement dans une commande sont prioritaires sur celles du fichier de configuration.


L'ordre de priorité est :


1. Option passée à la commande.
2. Valeur présente dans `config.yaml`.
3. Valeur par défaut définie dans le code.


## Définition des états des stations


Les états des stations sont déterminés à partir des informations fournies par GBFS.


Les règles retenues par notre groupe sont les suivantes :


| État | Définition |
|---|---|
| Hors service | Au moins un des indicateurs `is_installed`, `is_renting` ou `is_returning` est faux |
| Vide ou presque vide | Nombre de vélos inférieur ou égal au seuil `low_bikes` |
| Pleine ou presque pleine | Nombre de places libres inférieur ou égal au seuil `low_docks` |
| En service | Aucun des critères hors service n'est vérifié |


Une station hors service n'est pas comptabilisée une seconde fois dans les alertes de stations vides ou pleines.


Les seuils sont modifiables dans le fichier `config.yaml`.


### Recherche des stations avec la commande velo station search


La recherche par nom utilise des expressions régulières.


**Comportement retenu :**


- Recherche sans distinction entre majuscules et minuscules.
- Recherche partielle dans le nom des stations.
- [Préciser ici si les accents sont ignorés.]
- Affichage de l'identifiant et du nom des stations correspondantes.

## Pour lancer les tests :


```bash
uv run pytest
```


Pour vérifier la qualité du code avec Ruff :


```bash
uv run ruff check
```


