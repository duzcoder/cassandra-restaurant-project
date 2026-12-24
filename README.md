# Restaurants et inspections avec Apache Cassandra

Projet pédagogique consacré à la modélisation orientée requêtes, au chargement
de données et aux requêtes CQL avec Apache Cassandra.

## Données et licence

Les fichiers `restaurants.csv` et `restaurants_inspections.rar` sont inclus
dans ce dépôt. Ils ont été créés pour ce projet. Le document de l'énoncé n'est
pas inclus. Le CSV extrait et les fichiers intermédiaires produits par le
traitement sont exclus du contrôle de version.

Le script `prepare_data.py` utilise les entrées suivantes à la racine du projet :

- `restaurants.csv` : données des restaurants, sans ligne d'en-tête;
- `restaurants_inspections.rar` : archive contenant les données d'inspection;
- `restaurants_inspections.csv` : données d'inspection extraites de l'archive,
  sans ligne d'en-tête.

Il génère `restaurants_inspections_load.csv` et
`restaurants_by_grade_a.csv`.

## Environnement

### Linux (Ubuntu/Debian, installation native sans Docker Desktop)

Cassandra 5.0 utilise Java 11 ou 17. `cqlsh` nécessite Python 3.8 à 3.13.
Les commandes suivantes installent Cassandra depuis le dépôt officiel Apache
(`50x` désigne la série 5.0) :

```bash
sudo apt-get update
sudo apt-get install -y openjdk-17-jdk curl ca-certificates python3 p7zip-full
java -version
python3 --version

sudo install -d -m 0755 /etc/apt/keyrings
curl -fsSL https://downloads.apache.org/cassandra/KEYS \
  | sudo tee /etc/apt/keyrings/apache-cassandra.asc >/dev/null
echo "deb [signed-by=/etc/apt/keyrings/apache-cassandra.asc] https://debian.cassandra.apache.org 50x main" \
  | sudo tee /etc/apt/sources.list.d/cassandra.sources.list

sudo apt-get update
sudo apt-get install -y cassandra
sudo systemctl enable --now cassandra
nodetool status
```

Le nœud doit apparaître `UN` (*Up/Normal*). Le shell CQL s'ouvre avec :

```bash
cqlsh
```

Extraction des inspections et préparation des fichiers CSV :

```bash
7z x restaurants_inspections.rar -o.
python3 prepare_data.py
```

### Windows

#### Option recommandée : Docker Desktop avec le backend WSL 2

Docker Desktop s'installe depuis la
[documentation officielle](https://docs.docker.com/desktop/setup/install/windows-install/)
ou avec `winget` dans PowerShell :

```powershell
winget install -e --id Docker.DockerDesktop
```

Après le redémarrage éventuel, Docker Desktop doit indiquer **Engine running**.
Les commandes suivantes s'exécutent dans une nouvelle fenêtre PowerShell.
Python 3.8 à 3.13 est requis pour la préparation des données; l'installateur
est disponible sur [python.org](https://www.python.org/downloads/windows/) :

```powershell
py -3 --version
docker --version
docker info
docker volume create cassandra-data
docker run --name cassandra-lab -p 9042:9042 `
  -v cassandra-data:/var/lib/cassandra -d cassandra:5.0
docker logs -f cassandra-lab
```

La commande `docker run` sert à la création initiale du conteneur. Pour les
démarrages suivants, `docker start cassandra-lab` réutilise le conteneur et le
volume persistant.

Une fois `Startup complete` affiché, `Ctrl+C` ferme le suivi des journaux sans
arrêter le conteneur. Connexion à Cassandra :

```powershell
docker exec -it cassandra-lab cqlsh
```

L'archive `restaurants_inspections.rar` s'extrait avec 7-Zip. La préparation
des fichiers CSV s'effectue ensuite avec Python 3 :

```powershell
py -3 .\prepare_data.py
```

#### Option sans Docker Desktop : Ubuntu sous WSL 2

L'installation de WSL 2 et Ubuntu s'effectue depuis PowerShell administrateur :

```powershell
wsl --install -d Ubuntu
```

Après le redémarrage éventuel, l'installation de Cassandra s'effectue dans le
terminal Ubuntu en suivant la procédure **Linux (Ubuntu/Debian)** ci-dessus.
Les fichiers de données peuvent résider dans le répertoire Linux du projet ou
être accessibles via `/mnt/c/...`.

> Cassandra n'est pas installé nativement sous Windows dans ce guide. Les
> environnements pris en charge ici sont Docker Desktop et Linux sous WSL 2.

## Préparer les données

Le CSV des restaurants contient 8 colonnes sans en-tête. Le CSV d'inspections
contient 7 colonnes sans en-tête :

```text
restaurant_id,date,violation_code,description,critical_flag,score,grade
```

Après extraction de `restaurants_inspections.csv`, exécuter :

```powershell
py -3 .\prepare_data.py
```

ou sous Linux :

```bash
python3 prepare_data.py
```

Le script n'utilise que la bibliothèque standard de Python :

- ajoute `source_row_id` pour conserver les lignes répétées du fichier source;
- compte les lignes dont le score dépasse 30, avec et sans grade;
- crée `restaurants_by_grade_a.csv`, une ligne par restaurant ayant au moins
  un grade A.

Pour l'échantillon de référence, les résultats attendus sont 441 712 lignes
d'inspection, 60 785 lignes avec un score supérieur à 30, 7 629 avec un grade
renseigné parmi celles-ci, et 23 865 restaurants avec au moins un grade A.

## Schéma et import CQL

Le facteur de réplication 1 convient à un laboratoire à un seul nœud, pas à
une installation de production. Exécutez le schéma dans `cqlsh` :

```sql
CREATE KEYSPACE restaurant_lab
WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 1};

USE restaurant_lab;

CREATE TABLE restaurant (
    id int PRIMARY KEY,
    name text,
    borough text,
    buildingnum text,
    street text,
    zipcode text,
    phone text,
    cuisine_type text
);

CREATE TABLE inspection (
    restaurant_id int,
    inspection_date date,
    source_row_id int,
    violation_code text,
    violation_description text,
    critical_flag text,
    score int,
    grade text,
    PRIMARY KEY ((restaurant_id), inspection_date, source_row_id)
);

CREATE TABLE restaurants_by_borough (
    borough text,
    id int,
    name text,
    buildingnum text,
    street text,
    zipcode text,
    phone text,
    cuisine_type text,
    PRIMARY KEY ((borough), id)
);

CREATE TABLE restaurants_by_grade (
    grade text,
    restaurant_id int,
    restaurant_name text,
    PRIMARY KEY ((grade), restaurant_id)
);
```

`violation_code` n'est pas une clé primaire : le CSV contient des codes vides,
et Cassandra interdit les valeurs nulles dans les clés primaires.
`source_row_id` garde chaque ligne source distincte.

### Import avec Docker Desktop sous Windows

Dans PowerShell, depuis le répertoire du projet :

```powershell
docker cp .\restaurants.csv cassandra-lab:/tmp/restaurants.csv
docker cp .\restaurants_inspections_load.csv cassandra-lab:/tmp/restaurants_inspections_load.csv
docker cp .\restaurants_by_grade_a.csv cassandra-lab:/tmp/restaurants_by_grade_a.csv
```

Dans `cqlsh` :

```sql
USE restaurant_lab;

COPY restaurant (id, name, borough, buildingnum, street, zipcode, phone, cuisine_type)
FROM '/tmp/restaurants.csv'
WITH HEADER = false;

COPY inspection
(restaurant_id, inspection_date, violation_code, violation_description,
 critical_flag, score, grade, source_row_id)
FROM '/tmp/restaurants_inspections_load.csv'
WITH HEADER = true AND NULL = '';

COPY restaurants_by_borough
(id, name, borough, buildingnum, street, zipcode, phone, cuisine_type)
FROM '/tmp/restaurants.csv'
WITH HEADER = false;

COPY restaurants_by_grade (grade, restaurant_id, restaurant_name)
FROM '/tmp/restaurants_by_grade_a.csv'
WITH HEADER = true;
```

### Import avec Cassandra installé nativement sous Linux

Les mêmes commandes `COPY` s'exécutent dans `cqlsh`; chaque chemin `/tmp/...`
doit être remplacé par le chemin absolu du fichier sur l'hôte Linux, par
exemple `/home/<utilisateur>/cassandra-project/restaurants.csv`. `COPY` lit
les fichiers depuis la machine qui exécute `cqlsh`.

## Requêtes de l'exercice

```sql
-- Tous les restaurants (résultat volumineux)
SELECT * FROM restaurant;

-- Noms des restaurants
SELECT name FROM restaurant;

-- Restaurant 41569764
SELECT name, borough FROM restaurant WHERE id = 41569764;

-- Dates et grades; une ligne source par violation
SELECT inspection_date, grade
FROM inspection
WHERE restaurant_id = 41569764;

-- Cuisine française et Brooklyn : démonstrations simples avec filtrage
SELECT name FROM restaurant
WHERE cuisine_type = 'French' ALLOW FILTERING;

SELECT name FROM restaurant
WHERE borough = 'BROOKLYN' ALLOW FILTERING;

-- Score >= 10 pour le restaurant demandé
SELECT grade, score FROM inspection
WHERE restaurant_id = 41569764 AND score >= 10 ALLOW FILTERING;

-- Score > 30; grade peut être null
SELECT grade, score FROM inspection
WHERE score > 30 ALLOW FILTERING;
```

CQL ne permet pas de demander `grade IS NOT NULL` sur cette colonne non-clé.
Une agrégation filtrée sur l'ensemble de la table peut être coûteuse et
entraîner des délais d'attente; les comptes du jeu de données sont calculés par
le script ETL côté client.

## CQL avancé

### Recherche Brooklyn sans `ALLOW FILTERING`

La table `restaurants_by_borough` est modélisée pour cette requête :

```sql
SELECT name
FROM restaurants_by_borough
WHERE borough = 'BROOKLYN';
```

`borough` est la clé de partition; Cassandra peut donc lire directement la
partition correspondante.

### Index secondaires et traçage

```sql
CREATE INDEX IF NOT EXISTS restaurant_borough_idx ON restaurant (borough);
CREATE INDEX IF NOT EXISTS restaurant_cuisine_idx ON restaurant (cuisine_type);

TRACING ON
SELECT name FROM restaurant
WHERE borough = 'BROOKLYN' AND cuisine_type = 'French'
ALLOW FILTERING;
TRACING OFF
```

Sur Cassandra 5.0.9, cette requête a retourné 56 lignes et la trace a indiqué
`restaurant_cuisine_idx`. Le choix d'index peut dépendre de la version et des
données; lisez la trace plutôt que de présumer que les deux index ont été
utilisés.

### Restaurants ayant au moins un grade A

CQL ne joint pas `restaurant` et `inspection` et ne fournit pas de requête
`EXISTS` entre ces tables. La table dénormalisée `restaurants_by_grade`, remplie
par le traitement ETL, permet ensuite :

```sql
SELECT restaurant_name
FROM restaurants_by_grade
WHERE grade = 'A';
```

L'application ou le processus ETL doit maintenir cette table quand les
inspections changent.

## Arrêt, redémarrage et dépannage

Avec Docker Desktop :

```powershell
docker stop cassandra-lab
docker start cassandra-lab
docker logs --tail 50 cassandra-lab
```

- `Can't open ... for reading`: le fichier n'est pas au chemin visible par
  `cqlsh`; `docker cp` permet de le copier vers `/tmp` dans le conteneur.
- `Cannot insert null value for primary key`: une colonne de clé primaire est
  vide; `violation_code` ne fait pas partie de la clé primaire de la table
  `inspection`.
- Les agrégations avec `ALLOW FILTERING` sur toute la table peuvent être
  coûteuses dans un nœud de laboratoire. L'ETL ou une table dédiée à la requête
  constitue une solution adaptée.

## Dépôt GitHub

Le document de l'énoncé, les CSV extraits et les résultats générés sont ignorés
par Git. Initialisation d'un dépôt contenant le code, la documentation et les
données sources du projet :

```bash
git init
git add README.md .gitignore prepare_data.py restaurants.csv restaurants_inspections.rar
git status
```

## Références

- [Documentation officielle d'installation Apache Cassandra](https://cassandra.apache.org/doc/latest/cassandra/installing/installing.html)
- [Installation officielle de Docker Desktop sous Windows](https://docs.docker.com/desktop/setup/install/windows-install/)
