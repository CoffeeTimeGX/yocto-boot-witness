# Essai de la boucle sur une couche de démonstration

L’exemple cible **Yocto 5.0 Scarthgap**, avec un environnement de build Linux initialisé, systemd, une image démarrable par le contrôleur QEMU du BSP et un accès OEQA fonctionnel (réseau et SSH de test). Il utilise la valeur `MACHINE` déjà configurée. Les chemins de recherche des sources d’une recette ont évolué dans les versions suivantes ; porter la recette et vérifier les interfaces sur la branche cible avant de déclarer la couche compatible.

### Préparer un essai isolé

Travailler dans une copie jetable de la configuration du build et de la couche d’exemple. Le service de démonstration et le serveur SSH servent à cet essai. Pour vérifier ensuite une véritable image de livraison, employer ses propres artefacts et ses moyens d’accès prévus. Relever toute différence de configuration.

Dans le shell de build, définir `DEMO_LAYER` comme le chemin absolu de la copie de `meta-qemu-check` et `IMAGE` comme le nom de la recette image déjà utilisée pour cette machine. Ajouter la couche avec `bitbake-layers add-layer "$DEMO_LAYER"`. Ajouter les réglages suivants uniquement dans la configuration de l’essai. L’image de cette démonstration doit utiliser systemd comme init.

```bitbake
IMAGE_INSTALL:append = " qemu-check-demo"
IMAGE_CLASSES += "testimage"
TEST_TARGET = "qemu"
TEST_SUITES = "ping ssh qemucheckdemo"
TEST_OVERALL_TIMEOUT = "600"
```

Si le banc OEQA du projet fournit déjà un accès root par SSH fonctionnel, réutiliser sa configuration. Pour le seul essai local sur réseau isolé, une image dérivée de `core-image` peut employer `EXTRA_IMAGE_FEATURES += "ssh-server-dropbear debug-tweaks"` si elle n’a pas déjà d’autre serveur SSH et si ce mode d’accès convient à l’environnement. Cette configuration autorise un accès de développement et fait partie de l’identité de l’image de démonstration. Conserver la configuration réseau QEMU qui fonctionne pour le BSP.

### Exécuter le scénario vert

```sh
bitbake "$IMAGE"
bitbake -c testimage "$IMAGE"
```

L’invité exécute au boot un service oneshot qui lit sa configuration et écrit une valeur dans `/run/qemu-check-demo/result`. Le module `qemucheckdemo` expose cinq tests. Vérifier dans les résultats que chacun a été exécuté.

| Test | Résultat attendu |
|---|---|
| `test_installed_config` | La configuration installée contient `green`. |
| `test_unit_enabled` | L’unité est activée pour le démarrage. |
| `test_boot_result` | L’unité a démarré correctement et le résultat de ce boot vaut `indicator=green`. |
| `test_alternate_value` | Le vrai binaire accepte `amber` en entrée et produit `indicator=amber`. |
| `test_invalid_value` | Le binaire rejette `blue`, rend le code 2 et explique l’erreur. |

Conserver les résultats du run vert avant de déclencher le suivant. `bitbake -e "$IMAGE"` permet de retrouver les chemins effectifs, notamment `DEPLOY_DIR_IMAGE` et `TEST_LOG_DIR`. Identifier dans le journal les fichiers chargés au boot, résoudre les liens et conserver leurs empreintes à chaque itération.

### Introduire un défaut puis éprouver la correction

Uniquement dans la **copie jetable** de la couche, appliquer la mutation suivante. Elle simule un binaire qui ignore la valeur valide configurée et affiche toujours `amber`. Le vérificateur conserve les attentes initiales.

```sh
demo_script="$DEMO_LAYER/recipes-demo/qemu-check-demo/files/qemu-check-demo"
python3 - "$demo_script" <<'PY'
from pathlib import Path
import sys

script = Path(sys.argv[1])
source = script.read_text()
before = """printf 'indicator=%s\\n' "$colour" """
after = """printf 'indicator=%s\\n' 'amber' """
assert source.count(before) == 1, "source inattendue"
script.write_text(source.replace(before, after))
PY
bitbake "$IMAGE"
bitbake -c testimage "$IMAGE"
```

Le résultat attendu est un échec de `test_boot_result` avec `indicator=amber` au lieu de `indicator=green`. Les tests de présence, d’entrée alternative, d’activation et de rejet peuvent encore réussir. Localiser la faute en confrontant le fichier de configuration, la sortie à l’exécution et le diff du programme. Restaurer l’utilisation de `"$colour"` dans le programme de la couche, reconstruire puis rejouer exactement les mêmes tests. Le vérificateur doit obtenir un nouveau démarrage et cinq succès avec le contrat initial.

[Classe testimage de Scarthgap](https://github.com/openembedded/openembedded-core/blob/scarthgap/meta/classes-recipe/testimage.bbclass) · [Cas SSH sur lequel les tests dépendent](https://github.com/openembedded/openembedded-core/blob/scarthgap/meta/lib/oeqa/runtime/cases/ssh.py)

### Campagnes de qualification complémentaires

Repartir de la copie de référence entre deux expériences. Pour chacune, inscrire les assertions obligatoires avant le build et conserver les contrôles bloqués dans le bilan.

| Modification de l'essai | Verdict attendu et preuve à conserver |
|---|---|
| Construire le paquet de démonstration, puis retirer son inclusion de l'image de test et reconstruire celle-ci. | Si aucun autre paquet ne le réintroduit, pkgdata connaît le chemin, le manifeste de l'image omet le paquet et le fichier manque dans le rootfs. Les tests dépendant du service restent ouverts. |
| Renommer le fichier de configuration en mettant à jour le service, mais installer aussi une copie sous l'ancien nom. | Le service peut réussir. L'assertion indépendante « ancien chemin absent » doit échouer. |
| Fournir au vérificateur les traces du disque de la campagne précédente après avoir modifié le service. | L'empreinte du disque lancé diverge de celle du build attendu. Le vérificateur bloque la qualification de la nouvelle image. |
| Faire disparaître le noyau ou le disque de la copie de travail indiquée au lanceur. | Capturer le diagnostic de prévol ou de lancement. Le verdict d'exécution reste bloqué. |
| Réparer uniquement le fichier dans un invité démarré. | La réparation disparaît au démarrage depuis une nouvelle copie de l'image. Seule une correction dans la couche suivie d'une reconstruction permet de clôturer le défaut. |
