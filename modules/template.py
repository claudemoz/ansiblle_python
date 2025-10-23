"""Module pour le rendu de templates Jinja2."""

import logging
import os
import tempfile
from typing import Dict, Any
from jinja2 import Environment, FileSystemLoader, Template
from modules.ssh_connection import SSHConnection

logger = logging.getLogger(__name__)


class TemplateModule:
    """Module pour rendre des templates Jinja2 et les déployer."""

    @staticmethod
    def execute(connection: SSHConnection, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Rend un template Jinja2 avec des variables et le copie sur le serveur.

        Args:
            connection: Connexion SSH établie
            params: Dictionnaire contenant 'src' (fichier template),
                    'dest' (destination), et 'vars' (variables)

        Returns:
            Dictionnaire avec le résultat de l'exécution
        """
        template_src = params.get("src")
        dest = params.get("dest")
        variables = params.get("vars", {})

        if not template_src or not dest:
            return {
                "success": False,
                "message": "Paramètres 'src' et 'dest' requis",
                "changed": False,
            }

        try:
            # Charger et rendre le template
            if os.path.isfile(template_src):
                # Charger depuis un fichier
                template_dir = os.path.dirname(os.path.abspath(template_src))
                template_name = os.path.basename(template_src)
                env = Environment(loader=FileSystemLoader(template_dir))
                template = env.get_template(template_name)
            else:
                # Traiter comme du contenu direct
                template = Template(template_src)

            rendered_content = template.render(**variables)

            # Créer un fichier temporaire avec le contenu rendu
            with tempfile.NamedTemporaryFile(
                mode="w", delete=False, suffix=".tmp"
            ) as tmp_file:
                tmp_file.write(rendered_content)
                tmp_path = tmp_file.name

            # Déterminer si on a besoin de sudo pour écrire dans la destination
            # (chemins système nécessitant root)
            needs_sudo = dest.startswith(("/etc/", "/usr/", "/var/", "/opt/", "/sys/", "/proc/"))
            
            if needs_sudo:
                # Upload vers un emplacement temporaire accessible par l'utilisateur
                remote_tmp = f"/tmp/template_{os.path.basename(dest)}"
                success = connection.upload_file(tmp_path, remote_tmp)
                
                if success:
                    # Déplacer avec sudo vers la destination finale
                    move_cmd = f"sudo mv {remote_tmp} {dest}"
                    exit_code, stdout, stderr = connection.execute_command(move_cmd)
                    success = exit_code == 0
                    if not success:
                        logger.error(f"❌ Échec du déplacement vers {dest}: {stderr}")
            else:
                # Upload directement
                success = connection.upload_file(tmp_path, dest)

            # Nettoyer le fichier temporaire local
            os.unlink(tmp_path)

            if success:
                vars_str = ", ".join([f"{k}={v}" for k, v in variables.items()])
                logger.info(
                    f"✅ Template appliqué sur {dest} avec les variables : {vars_str}"
                )
                return {
                    "success": True,
                    "message": f"Template appliqué avec les variables : {vars_str}",
                    "changed": True,
                    "variables": variables,
                }
            else:
                logger.error(f"❌ Échec du déploiement du template vers {dest}")
                return {
                    "success": False,
                    "message": f"Échec du déploiement du template",
                    "changed": False,
                }

        except Exception as e:
            logger.error(f"❌ Erreur lors du rendu du template: {e}")
            return {
                "success": False,
                "message": str(e),
                "changed": False,
            }

