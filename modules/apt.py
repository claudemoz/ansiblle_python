"""Module pour la gestion de paquets apt."""

import logging
from typing import Dict, Any
from modules.ssh_connection import SSHConnection

logger = logging.getLogger(__name__)


class AptModule:
    """Module pour gérer les paquets Debian/Ubuntu via apt."""

    @staticmethod
    def execute(connection: SSHConnection, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Installe ou supprime un paquet via apt.

        Args:
            connection: Connexion SSH établie
            params: Dictionnaire contenant 'name' (nom du paquet) et
                    'state' ('present' ou 'absent')

        Returns:
            Dictionnaire avec le résultat de l'exécution
        """
        package_name = params.get("name")
        state = params.get("state", "present")

        if not package_name:
            return {
                "success": False,
                "message": "Paramètre 'name' manquant",
                "changed": False,
            }

        # Vérifier si le paquet est déjà installé
        check_cmd = f"dpkg -l | grep '^ii' | grep '{package_name}'"
        exit_code, stdout, stderr = connection.execute_command(check_cmd)
        is_installed = exit_code == 0

        if state == "present":
            if is_installed:
                logger.info(f"ℹ️  Paquet '{package_name}' déjà installé")
                return {
                    "success": True,
                    "message": f"Paquet '{package_name}' déjà installé",
                    "changed": False,
                }

            # Installer le paquet
            install_cmd = (
                f"sudo DEBIAN_FRONTEND=noninteractive apt-get install -y {package_name}"
            )
            exit_code, stdout, stderr = connection.execute_command(install_cmd)

            if exit_code == 0:
                logger.info(f"✅ Paquet '{package_name}' installé")
                return {
                    "success": True,
                    "message": f"Paquet '{package_name}' installé",
                    "changed": True,
                }
            else:
                logger.error(
                    f"❌ Échec de l'installation de '{package_name}': {stderr}"
                )
                return {
                    "success": False,
                    "message": stderr,
                    "changed": False,
                }

        elif state == "absent":
            if not is_installed:
                logger.info(f"ℹ️  Paquet '{package_name}' déjà absent")
                return {
                    "success": True,
                    "message": f"Paquet '{package_name}' déjà absent",
                    "changed": False,
                }

            # Supprimer le paquet
            remove_cmd = (
                f"sudo DEBIAN_FRONTEND=noninteractive apt-get remove -y {package_name}"
            )
            exit_code, stdout, stderr = connection.execute_command(remove_cmd)

            if exit_code == 0:
                logger.info(f"✅ Paquet '{package_name}' supprimé")
                return {
                    "success": True,
                    "message": f"Paquet '{package_name}' supprimé",
                    "changed": True,
                }
            else:
                logger.error(
                    f"❌ Échec de la suppression de '{package_name}': {stderr}"
                )
                return {
                    "success": False,
                    "message": stderr,
                    "changed": False,
                }

        else:
            return {
                "success": False,
                "message": f"État invalide: {state}. Utilisez 'present' ou 'absent'",
                "changed": False,
            }

