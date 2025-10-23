# Orchestrateur Ansible Simplifié

Un outil d'automatisation DevOps léger inspiré d'Ansible, capable d'orchestrer des actions techniques sur des serveurs distants via SSH.

## 🎯 Fonctionnalités

- **Connexion SSH sécurisée** : Support de l'authentification par mot de passe ou clé SSH
- **Modules multiples** :
  - `command` : Exécution de commandes shell
  - `apt` : Gestion de paquets Debian/Ubuntu
  - `sysctl` : Configuration de paramètres noyau
  - `service` : Gestion de services (démarrage/arrêt)
  - `copy` : Copie de fichiers locaux vers serveurs distants
  - `template` : Rendu de templates Jinja2
- **Format YAML** : Configuration claire et lisible
- **Journalisation** : Logs détaillés de toutes les opérations
- **Conformité PEP8** : Code formaté avec Black

## 📦 Installation

```bash
pip install -r requirements.txt
```

## 🚀 Utilisation

```bash
python execute_tasks.py -f todos.yaml -i inventory.yaml
```

### Options

- `-f, --file` : Chemin vers le fichier YAML des tâches à exécuter
- `-i, --inventory` : Chemin vers le fichier YAML de l'inventaire des serveurs

## 📝 Format des fichiers

### inventory.yaml

```yaml
hosts:
  webserver:
    host: 192.168.1.10
    port: 22
    username: admin
    password: secret123
    # OU
    # key_file: /path/to/private_key
```

### todos.yaml

```yaml
tasks:
  - name: "Installer nginx"
    module: apt
    params:
      name: nginx
      state: present

  - name: "Démarrer nginx"
    module: service
    params:
      name: nginx
      state: started

  - name: "Exécuter une commande"
    module: command
    params:
      cmd: "echo 'Hello World' > /tmp/hello.txt"
```

## 📊 Format de sortie

```
2025-07-03 10:30:21 - main - INFO - Connexion à webserver (192.168.1.10:22)
[webserver] ✅ Paquet 'nginx' installé
[webserver] ✅ Service 'nginx' démarré
[webserver] ✅ Commande exécutée avec succès
2025-07-03 10:30:30 - main - INFO - Fin de traitement pour webserver

Résumé :
✔️ webserver : 3 tâches réussies / 3
```

## 🏗️ Architecture

```
exo_ansible/
├── execute_tasks.py       # Script principal
├── modules/
│   ├── __init__.py
│   ├── ssh_connection.py  # Gestion SSH
│   ├── command.py         # Module command
│   ├── apt.py             # Module apt
│   ├── sysctl.py          # Module sysctl
│   ├── service.py         # Module service
│   ├── copy.py            # Module copy
│   └── template.py        # Module template
├── inventory.yaml         # Exemple d'inventaire
├── todos.yaml             # Exemple de tâches
├── requirements.txt       # Dépendances
└── README.md             # Documentation
```

## ⚠️ Notes de sécurité

- Les mots de passe en clair dans les fichiers YAML sont déconseillés en production
- Privilégiez l'authentification par clé SSH
- Assurez-vous que les fichiers d'inventaire ont les permissions appropriées (600)

## 📄 Licence

Projet éducatif - Libre d'utilisation


