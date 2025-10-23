"""Module pour la gestion de services système."""

import logging
from typing import Dict, Any
from modules.ssh_connection import SSHConnection

logger = logging.getLogger(__name__)


class ServiceModule:
    """Module pour gérer les services système via systemctl."""

    @staticmethod
    def execute(connection: SSHConnection, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Démarre, arrête ou redémarre un service.

        Args:
            connection: Connexion SSH établie
            params: Dictionnaire contenant 'name' (nom du service) et
                    'state' ('started', 'stopped', 'restarted')

        Returns:
            Dictionnaire avec le résultat de l'exécution
        """
        service_name = params.get("name")
        state = params.get("state", "started")

        if not service_name:
            return {
                "success": False,
                "message": "Paramètre 'name' manquant",
                "changed": False,
            }

        # Vérifier si le service existe
        exists_cmd = f"sudo systemctl list-unit-files {service_name}.service"
        exit_code_exists, stdout_exists, _ = connection.execute_command(exists_cmd)
        
        if exit_code_exists != 0 or service_name not in stdout_exists:
            logger.warning(f"⚠️  Service '{service_name}' n'existe pas sur le système")
            return {
                "success": True,  # On considère comme succès (idempotence)
                "message": f"Service '{service_name}' n'existe pas (ignoré)",
                "changed": False,
                "skipped": True,
            }

        # Vérifier l'état actuel du service
        check_cmd = f"sudo systemctl is-active {service_name}"
        exit_code, stdout, stderr = connection.execute_command(check_cmd)
        is_active = stdout.strip() == "active"

        if state == "started":
            if is_active:
                logger.info(f"ℹ️  Service '{service_name}' déjà actif")
                return {
                    "success": True,
                    "message": f"Service '{service_name}' déjà actif",
                    "changed": False,
                }

            # Démarrer le service
            start_cmd = f"sudo systemctl start {service_name}"
            exit_code, stdout, stderr = connection.execute_command(start_cmd)

            if exit_code == 0:
                logger.info(f"✅ Service '{service_name}' démarré")
                return {
                    "success": True,
                    "message": f"Service '{service_name}' démarré",
                    "changed": True,
                }
            else:
                logger.error(f"❌ Échec du démarrage de '{service_name}': {stderr}")
                return {
                    "success": False,
                    "message": stderr,
                    "changed": False,
                }

        elif state == "stopped":
            if not is_active:
                logger.info(f"ℹ️  Service '{service_name}' déjà arrêté")
                return {
                    "success": True,
                    "message": f"Service '{service_name}' déjà arrêté",
                    "changed": False,
                }

            # Arrêter le service
            stop_cmd = f"sudo systemctl stop {service_name}"
            exit_code, stdout, stderr = connection.execute_command(stop_cmd)

            if exit_code == 0:
                logger.info(f"✅ Service '{service_name}' arrêté")
                return {
                    "success": True,
                    "message": f"Service '{service_name}' arrêté",
                    "changed": True,
                }
            else:
                logger.error(f"❌ Échec de l'arrêt de '{service_name}': {stderr}")
                return {
                    "success": False,
                    "message": stderr,
                    "changed": False,
                }

        elif state == "restarted":
            # Redémarrer le service
            restart_cmd = f"sudo systemctl restart {service_name}"
            exit_code, stdout, stderr = connection.execute_command(restart_cmd)

            if exit_code == 0:
                logger.info(f"✅ Service '{service_name}' redémarré")
                return {
                    "success": True,
                    "message": f"Service '{service_name}' redémarré",
                    "changed": True,
                }
            else:
                logger.error(f"❌ Échec du redémarrage de '{service_name}': {stderr}")
                return {
                    "success": False,
                    "message": stderr,
                    "changed": False,
                }

        else:
            return {
                "success": False,
                "message": f"État invalide: {state}. Utilisez 'started', 'stopped' ou 'restarted'",
                "changed": False,
            }

