# Sonde native, bibliothèque partagée et plugins

Le paquet `qemu-check-probe` installe un CLI, la bibliothèque dynamique `libqemucheck.so.1` et le plugin par défaut `scale.so`. Le CLI valide un entier décimal signé de −10 000 à +10 000. La bibliothèque ouvre le plugin par `dlopen`, résout le descripteur `qemu_check_plugin`, contrôle sa version d’ABI, puis appelle sa fonction. Le plugin renvoie le double. Un fixture séparé annonce volontairement une ABI incompatible.

### Essai hôte Linux

Depuis la racine du dépôt, avec Python 3, GNU Make et un compilateur C dans le PATH :

```sh
CC=gcc python3 examples/check-runtime-probes.py
```

Le script compile dans un dossier temporaire, utilise une recherche de bibliothèques limitée au processus de démonstration et vérifie vingt invocations du binaire, sorties standard et d’erreur comprises. Cet essai couvre le comportement natif. Le packaging de la cible, son chargeur et l’édition de liens croisée sont couverts dans l’invité QEMU.

### Essai OEQA sur la MACHINE du projet

Réutiliser [l’environnement Scarthgap et l’accès de test SSH](README.md). La couche doit être présente dans `BBLAYERS`. Pour **ce scénario**, ajouter les paquets à la configuration de l’image de démonstration. Employer un seul réglage effectif de `TEST_SUITES` qui conserve les suites requises par le projet.

```bitbake
IMAGE_INSTALL:append = " qemu-check-probe qemu-check-probe-fixtures"
IMAGE_CLASSES += "testimage"
TEST_TARGET = "qemu"
TEST_SUITES = "ping ssh qemucheckprobe"
```

Pour exécuter aussi l’exemple de service systemd, ajouter `qemu-check-demo` à l’image et `qemucheckdemo` aux suites. La sonde de chargement ne dépend pas du système d’init. Construire puis tester la recette image **déjà choisie pour la machine** dans son environnement initialisé :

```sh
bitbake "$IMAGE"
bitbake -c testimage "$IMAGE"
```

| Cas OEQA | Observation attendue |
|---|---|
| `test_default_plugin` | `21` produit `scaled=42` via le chemin compilé et la bibliothèque installée. |
| `test_valid_boundaries` | Les deux bornes inclusives et zéro donnent le double exact. |
| `test_invalid_values` | Vide, espaces, signe seul, texte, décimale, bornes dépassées et valeur dépassant un `long` donnent le code 2 et le diagnostic numérique. |
| `test_wrong_arity` | L’usage s’affiche avec le code 2 pour les arguments manquants ou en surplus. |
| `test_missing_plugin` | Un chemin impossible à ouvrir donne le code 3. |
| `test_missing_entry` | Un ELF chargeable sans symbole d’entrée donne le code 4. |
| `test_wrong_plugin_abi` | Un plugin présent qui expose la mauvaise version donne le code 5. |

Collecter le manifeste de paquets et les sept résultats OEQA individuels avec les identités de boot et les journaux des deux agents. Si le paquet de fixtures manque, le dernier test reçoit le code 3 au lieu de 5 : le rapport doit distinguer un défaut d’installation d’un rejet d’ABI effectivement exercé. À chaque correction de la recette ou du code, reconstruire et rejouer le même scénario.
