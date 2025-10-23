"""Module pour l'exécution de commandes shell."""

import logging
from typing import Dict, Any
from modules.ssh_connection import SSHConnection

logger = logging.getLogger(__name__)


class CommandModule:
    """Module pour exécuter des commandes shell sur un serveur distant."""

    @staticmethod
    def execute(connection: SSHConnection, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Exécute une commande shell.

        Args:
            connection: Connexion SSH établie
            params: Dictionnaire contenant 'cmd' ou 'command' (commande à exécuter)

        Returns:
            Dictionnaire avec le résultat de l'exécution
        """
        cmd = params.get("cmd") or params.get("command")
        if not cmd:
            return {
                "success": False,
                "message": "Paramètre 'cmd' manquant",
                "changed": False,
            }

        exit_code, stdout, stderr = connection.execute_command(cmd)

        success = exit_code == 0
        message = stdout if success else stderr

        if success:
            logger.info(f"✅ Commande exécutée avec succès : {cmd}")
        else:
            logger.error(f"❌ Échec de la commande : {cmd} - {stderr}")

        return {
            "success": success,
            "message": message,
            "changed": True,
            "exit_code": exit_code,
            "stdout": stdout,
            "stderr": stderr,
        }

