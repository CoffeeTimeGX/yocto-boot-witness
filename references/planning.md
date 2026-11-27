# Sélectionner les contrôles

Le planificateur relie les chemins de l’inventaire à des familles de pannes et conserve les exigences formulées par le projet. Exécuter depuis l’environnement où se trouvent les inventaires et le skill. Dans les exemples, `SKILL` contient le chemin absolu du skill, et `RUN` celui d’un dossier de campagne existant.

```sh
python3 "$SKILL/scripts/inventory.py" --repo meta-produit --base HEAD > "$RUN/produit.json"
python3 "$SKILL/scripts/plan_checks.py" \
  --inventory "produit=$RUN/produit.json" \
  --domain service --domain network \
  --contract 'api.ready=Après le boot, GET /ready depuis le client du LAN renvoie HTTP 200 et ready=true en moins de 30 secondes.' \
  --output "$RUN/plan.json"
```

Pour un renommage d’une bibliothèque dans une couche et une migration de son consommateur dans une autre, produire d’abord les deux inventaires puis :

```sh
python3 "$SKILL/scripts/plan_checks.py" \
  --inventory "moteur=$RUN/moteur.json" --inventory "client=$RUN/client.json" \
  --domain library --domain dependency \
  --contract 'client.decode=Le client livré décode le fichier témoin et affiche 37 en utilisant la nouvelle bibliothèque.'
```

L’outil écrit le JSON sur la sortie standard, ou crée le fichier neuf demandé par `--output`. Le code 0 signifie que la sélection a réussi. Le code 2 signale une entrée invalide ou une erreur de fichier. L’outil lit du JSON local et ne lance aucune commande dans l’invité.

## Lire le plan

- `paths` conserve couche, statut, ancien et nouveau chemins et domaines inférés. `domain_sources` associe chaque domaine détecté à ses origines. En cas de copie, les deux côtés sont inspectés. En cas de suppression ou de renommage, le contrôle supplémentaire `change.retired` suit le sort de l’ancien élément.
- `suggested_checks` regroupe par ordre de priorité des lignes identifiées de manière stable. Un même modèle de contrôle peut servir plusieurs exigences de chemins ou de composants distincts. Décliner alors les IDs exécutables, par exemple `client.alpha.decode` et `client.beta.decode`.
- **P0** désigne une preuve décisive d’identité, d’intégrité ou du comportement nominal. **P1** localise les erreurs d’intégration et couvre les pannes courantes. **P2** explore les conditions particulières telles qu’une perte de liaison, une interruption d’update ou une limite de capacité. Le contrat prévaut. Une récupération après coupure exigée par le produit devient obligatoire.
- `yocto_qa` regroupe les contrôles effectués pendant le build selon la configuration QA active. `integration` recoupe métadonnées, pièces et artefacts effectivement produits. `functional` exerce le comportement dans un invité démarré ; le scénario peut aussi nécessiter un client extérieur. Pour chaque ligne, `failure` décrit la panne recherchée, `probe` le stimulus et `oracle` l’observation à préciser. Les noms des diagnostics QA et les exemptions dépendent de la branche. [Contrôles QA de Scarthgap](https://docs.yoctoproject.org/scarthgap/ref-manual/qa-checks.html)
- `contract_expectations` conserve chaque assertion donnée par `--contract` sous son ID. Copier les assertions retenues dans `expectations` et leurs IDs dans `required_tests` du manifeste seulement après avoir fixé les entrées, le lieu d’observation, le résultat attendu et le délai. Consigner les contrôles du build dans les événements et les observations de boot dans les runs. [Format du rapport](report.md)

## Domaine, portée et inconnus

Les familles disponibles sont `baseline`, `metadata`, `patch`, `library`, `cli`, `service`, `dependency`, `config`, `storage`, `network`, `update`, `kernel`, `access`, `time`, `python`, `locale`, `tls` et `lifecycle`. Les motifs et les fiches détaillées figurent dans le [catalogue JSON](catalog.json).

Les suffixes servent de piste. Un `.py` peut être un outil de build, un test OEQA ou un programme de la cible. Une recette `.bb` peut gérer une bibliothèque sans que son nom l’indique. Lire son diff pour identifier les consommateurs, les tâches et les dépendances ; compléter avec `--domain` pour sélectionner le domaine fonctionnel pertinent. Les domaines explicites s’appliquent à la campagne entière. Un contrat en texte libre est conservé à l’identique. L’outil ne déduit aucune sémantique d’une phrase, ne lit pas le contenu des fichiers et ne produit aucun verdict de test.

Les chemins sans motif figurent dans `unclassified_paths`, même avec un domaine explicite. Il appartient aux agents d’établir leur rôle ou d’expliquer leur exclusion. Lorsque `needs_behavior_contract` vaut `true`, demander l’effet observable si celui-ci ne ressort pas du projet. Une seule attente explicite ne suffit pas nécessairement à couvrir tout le diff.

Les membres de couches homonymes restent distincts grâce au couple couche–chemin. Les motifs compatibles s’additionnent, par exemple `pyproject.toml` suggère configuration, dépendances et Python. Les modèles sont dédupliqués par ID. Les étiquettes de couche, les clés JSON et les IDs de contrat dupliqués, ainsi que les collisions entre contrat et ID réservé du catalogue, sont rejetés. Inspecter les changements de BSP ou de métadonnées à portée large même si le catalogue ne suggère que des contrôles génériques.

### Cas d’images minimales

Le domaine `cli` propose de tester un script qui dépend des options d’un utilitaire fourni par BusyBox ou par un paquet GNU. Le domaine `python` couvre l’appel d’une extension native, les imports différés et les données installées avec le paquet. Le domaine `locale` teste un flux non ASCII avec l’identité et le paramétrage réels du consommateur. Le domaine `tls` teste un client sur une dépendance locale, avec une chaîne valide puis un certificat hors validité à heure fixée. Le plan sélectionne ces domaines sur indice de chemin ou à la demande, par exemple `--domain tls` pour qualifier le client d’une recette dont le nom ne mentionne aucun certificat.
