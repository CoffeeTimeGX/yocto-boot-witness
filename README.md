# Yocto Boot Witness

Un skill Codex pour répondre à une question de validation embarquée : **le changement de ma couche Yocto fonctionne-t-il dans l’image que je vais livrer ?**

Un agent exécute les contrôles. Un deuxième agent examine les preuves et rejoue les tests décisifs dans un invité QEMU propre. La campagne conserve la `MACHINE` du projet. Le BSP doit permettre le démarrage de cette image sous QEMU pour obtenir un verdict d’exécution.

## Installation

Cloner le dépôt dans le répertoire personnel des skills Codex, puis ouvrir un nouveau chat :

```sh
git clone https://github.com/CoffeeTimeGX/yocto-boot-witness.git ~/.codex/skills/yocto-boot-witness
```

Depuis le projet Yocto, par exemple :

> $yocto-boot-witness Vérifie le diff depuis origin/main pour mon image de production avec la MACHINE du build. Le service doit lire la nouvelle configuration au démarrage et répondre sur le port 9090. Lance un exécuteur et un vérificateur. Si le test échoue, corrige la couche puis rejoue-le.

Le skill réutilise un environnement de build Yocto initialisé, le lanceur QEMU du projet et ses moyens d’accès à l’invité. Les utilitaires locaux requièrent Python 3.10+ et Git. Les conditions spécifiques de la couche de démonstration sont dans [le scénario Scarthgap](examples/README.md).

## Utilisation et résultats

- [Instructions du skill](SKILL.md) et missions de [l’exécuteur](references/executor.md) et du [vérificateur](references/verifier.md).
- [Catalogue des batteries](references/batteries.md) et [checklist de clôture](references/checklist.md).
- [Format de campagne et génération des rapports Markdown et JSON](references/report.md).
- [Exemple reproductible](examples/README.md) avec cinq tests OEQA et injection d’un défaut de lecture de configuration.

L’inventaire Git inclut les changements locaux nets par rapport à la base et les fichiers non suivis non ignorés. Lancer l’outil dans chaque couche concernée. Les rapports conservent les chemins des preuves pour éviter de transmettre des journaux entiers aux deux agents.

## Niveau de validation

La suite Python se lance avec `python -m unittest discover -s tests -v`. Le programme de démonstration peut également être exercé dans un shell POSIX. La construction Scarthgap et le scénario OEQA de bout en bout restent à exécuter sur un hôte Linux doté d’un BSP compatible et de QEMU. La démonstration documente les résultats attendus pour chaque étape.
