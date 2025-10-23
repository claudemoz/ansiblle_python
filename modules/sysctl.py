"""Module pour la configuration de paramètres noyau via sysctl."""

import logging
from typing import Dict, Any
from modules.ssh_connection import SSHConnection

logger = logging.getLogger(__name__)


class SysctlModule:
    """Module pour configurer les paramètres du noyau Linux."""

    @staticmethod
    def execute(connection: SSHConnection, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Configure un paramètre sysctl.

        Args:
            connection: Connexion SSH établie
            params: Dictionnaire contenant 'name' ou 'attribute' (nom du paramètre),
                    'value' (valeur) et optionnellement 'permanent' (bool)

        Returns:
            Dictionnaire avec le résultat de l'exécution
        """
        param_name = params.get("name") or params.get("attribute")
        param_value = params.get("value")
        permanent = params.get("permanent", False)

        if not param_name or param_value is None:
            return {
                "success": False,
                "message": "Paramètres 'name' et 'value' requis",
                "changed": False,
            }

        # Trouver le chemin de sysctl (peut être dans /usr/sbin/, /sbin/, ou dans PATH)
        find_cmd = "command -v sysctl || which sysctl || echo /usr/sbin/sysctl"
        _, sysctl_path, _ = connection.execute_command(find_cmd)
        sysctl_path = sysctl_path.strip().split('\n')[0]  # Prendre la première ligne
        
        if not sysctl_path or sysctl_path == "":
            sysctl_path = "/usr/sbin/sysctl"  # Fallback par défaut
        
        logger.debug(f"Utilisation de sysctl à : {sysctl_path}")

        # Vérifier la valeur actuelle
        check_cmd = f"{sysctl_path} -n {param_name}"
        exit_code, current_value, stderr = connection.execute_command(check_cmd)

        if exit_code != 0:
            logger.error(f"❌ Paramètre '{param_name}' non trouvé: {stderr}")
            return {
                "success": False,
                "message": f"Paramètre '{param_name}' non trouvé",
                "changed": False,
            }

        current_value = current_value.strip()
        target_value = str(param_value).strip()

        if current_value == target_value and not permanent:
            logger.info(f"ℹ️  Paramètre '{param_name}' déjà à la valeur {target_value}")
            return {
                "success": True,
                "message": f"Paramètre '{param_name}' déjà à la valeur {target_value}",
                "changed": False,
            }

        # Appliquer la nouvelle valeur
        set_cmd = f"sudo {sysctl_path} -w {param_name}={param_value}"
        exit_code, stdout, stderr = connection.execute_command(set_cmd)

        if exit_code != 0:
            logger.error(f"❌ Échec de la configuration de '{param_name}': {stderr}")
            return {
                "success": False,
                "message": stderr,
                "changed": False,
            }

        # Rendre permanent si demandé
        if permanent:
            persist_cmd = (
                f"echo '{param_name}={param_value}' | sudo tee -a /etc/sysctl.conf"
            )
            connection.execute_command(persist_cmd)
            logger.info(
                f"✅ Paramètre système '{param_name}' = {param_value} (permanent)"
            )
            persistence = "permanent"
        else:
            logger.info(
                f"✅ Paramètre système '{param_name}' = {param_value} (non permanent)"
            )
            persistence = "non permanent"

        return {
            "success": True,
            "message": f"Paramètre '{param_name}' = {param_value} ({persistence})",
            "changed": True,
        }

