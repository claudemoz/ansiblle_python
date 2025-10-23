"""
Orchestrateur d'automatisation type Ansible simplifié.

Ce script permet d'exécuter des tâches d'automatisation sur des serveurs distants
via SSH, en lisant des fichiers de configuration YAML.
"""

import logging
import sys
from datetime import datetime
from typing import Dict, List, Any
import click
import yaml
from modules.ssh_connection import SSHConnection
from modules.command import CommandModule
from modules.apt import AptModule
from modules.sysctl import SysctlModule
from modules.service import ServiceModule
from modules.copy import CopyModule
from modules.template import TemplateModule

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("main")

# Mapping des modules disponibles
MODULES = {
    "command": CommandModule,
    "apt": AptModule,
    "sysctl": SysctlModule,
    "service": ServiceModule,
    "copy": CopyModule,
    "template": TemplateModule,
}


def load_yaml_file(file_path: str) -> Dict[str, Any]:
    """
    Charge un fichier YAML.

    Args:
        file_path: Chemin vers le fichier YAML

    Returns:
        Dictionnaire contenant les données du fichier
    """
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        logger.error(f"Fichier non trouvé: {file_path}")
        sys.exit(1)
    except yaml.YAMLError as e:
        logger.error(f"Erreur lors du parsing YAML de {file_path}: {e}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Erreur lors du chargement de {file_path}: {e}")
        sys.exit(1)


def execute_task(
    connection: SSHConnection, task: Dict[str, Any], host_name: str
) -> Dict[str, Any]:
    """
    Exécute une tâche sur un serveur distant.

    Args:
        connection: Connexion SSH établie
        task: Dictionnaire décrivant la tâche
        host_name: Nom de l'hôte pour le logging

    Returns:
        Résultat de l'exécution de la tâche
    """
    task_name = task.get("name", "Sans nom")
    module_name = task.get("module")
    params = task.get("params", {})

    if not module_name:
        logger.error(f"[{host_name}] ❌ Tâche '{task_name}': module non spécifié")
        return {"success": False, "message": "Module non spécifié"}

    if module_name not in MODULES:
        logger.error(
            f"[{host_name}] ❌ Tâche '{task_name}': module '{module_name}' inconnu"
        )
        return {"success": False, "message": f"Module '{module_name}' inconnu"}

    logger.info(f"[{host_name}] Exécution de '{task_name}' (module: {module_name})")

    # Exécuter le module
    module = MODULES[module_name]
    result = module.execute(connection, params)

    # Afficher le résultat
    if result.get("success"):
        logger.info(f"[{host_name}] ✅ {result.get('message', 'Succès')}")
    else:
        logger.error(f"[{host_name}] ❌ {result.get('message', 'Échec')}")

    return result


def process_host(
    host_name: str, host_config: Dict[str, Any], tasks: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Traite toutes les tâches pour un hôte donné.

    Args:
        host_name: Nom de l'hôte
        host_config: Configuration de l'hôte (IP, port, credentials)
        tasks: Liste des tâches à exécuter

    Returns:
        Résumé de l'exécution (succès, échecs)
    """
    # Support pour différents formats de configuration d'hôte
    host = host_config.get("host") or host_config.get("ssh_address")
    port = host_config.get("port") or host_config.get("ssh_port", 22)
    
    # Gestion des credentials dans une sous-section "identifier"
    identifier = host_config.get("identifier", {})
    username = host_config.get("username") or identifier.get("ssh_user")
    password = host_config.get("password") or identifier.get("ssh_password")
    key_file = host_config.get("key_file") or identifier.get("ssh_key_file")

    logger.info(f"Connexion à {host_name} ({host}:{port})")

    # Établir la connexion SSH
    connection = SSHConnection(
        host=host,
        username=username,
        port=port,
        password=password,
        key_file=key_file,
    )

    if not connection.connect():
        logger.error(f"Impossible de se connecter à {host_name}")
        return {"success": 0, "failed": len(tasks), "total": len(tasks)}

    # Exécuter toutes les tâches
    results = []
    for task in tasks:
        result = execute_task(connection, task, host_name)
        results.append(result)

    # Fermer la connexion
    connection.close()

    logger.info(f"Fin de traitement pour {host_name}")

    # Calculer les statistiques
    success_count = sum(1 for r in results if r.get("success"))
    failed_count = len(results) - success_count

    return {
        "success": success_count,
        "failed": failed_count,
        "total": len(results),
    }


@click.command()
@click.option(
    "-f",
    "--file",
    "tasks_file",
    required=True,
    type=click.Path(exists=True),
    help="Chemin vers le fichier YAML des tâches à exécuter",
)
@click.option(
    "-i",
    "--inventory",
    "inventory_file",
    required=True,
    type=click.Path(exists=True),
    help="Chemin vers le fichier YAML de l'inventaire des serveurs",
)
def main(tasks_file: str, inventory_file: str):
    """
    Orchestrateur d'automatisation type Ansible simplifié.

    Exécute des tâches définies dans un fichier YAML sur des serveurs distants
    listés dans un inventaire.
    """
    logger.info("=" * 70)
    logger.info("Démarrage de l'orchestrateur d'automatisation")
    logger.info("=" * 70)

    # Charger les fichiers de configuration
    logger.info(f"Chargement des tâches depuis {tasks_file}")
    tasks_config = load_yaml_file(tasks_file)
    # Support pour deux formats : liste directe ou dictionnaire avec clé "tasks"
    if isinstance(tasks_config, list):
        tasks = tasks_config
    else:
        tasks = tasks_config.get("tasks", [])

    logger.info(f"Chargement de l'inventaire depuis {inventory_file}")
    inventory_config = load_yaml_file(inventory_file)
    hosts = inventory_config.get("hosts", {})

    if not tasks:
        logger.warning("Aucune tâche à exécuter")
        return

    if not hosts:
        logger.warning("Aucun hôte dans l'inventaire")
        return

    logger.info(f"Nombre de tâches: {len(tasks)}")
    logger.info(f"Nombre d'hôtes: {len(hosts)}")
    logger.info("=" * 70)

    # Traiter chaque hôte
    summary = {}
    for host_name, host_config in hosts.items():
        try:
            result = process_host(host_name, host_config, tasks)
            summary[host_name] = result
        except Exception as e:
            logger.error(f"Erreur lors du traitement de {host_name}: {e}")
            summary[host_name] = {
                "success": 0,
                "failed": len(tasks),
                "total": len(tasks),
            }

    # Afficher le résumé final
    logger.info("=" * 70)
    logger.info("Résumé :")
    logger.info("")

    for host_name, stats in summary.items():
        if stats["failed"] == 0:
            symbol = "✔️"
            status = "réussies"
        else:
            symbol = "⚠️"
            status = f"réussies, {stats['failed']} échouées"

        logger.info(
            f"{symbol} {host_name} : {stats['success']} tâches {status} / {stats['total']}"
        )

    logger.info("=" * 70)
    logger.info("Fin de l'exécution")


if __name__ == "__main__":
    main()

