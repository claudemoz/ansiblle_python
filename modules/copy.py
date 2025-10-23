"""Module pour la copie de fichiers."""

import logging
from typing import Dict, Any
from modules.ssh_connection import SSHConnection

logger = logging.getLogger(__name__)


class CopyModule:
    """Module pour copier des fichiers entre local et distant."""

    @staticmethod
    def execute(connection: SSHConnection, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Copie un fichier local vers le serveur distant ou vice-versa.

        Args:
            connection: Connexion SSH établie
            params: Dictionnaire contenant 'src' (source), 'dest' (destination),
                    et optionnellement 'direction' ('upload' ou 'download')

        Returns:
            Dictionnaire avec le résultat de l'exécution
        """
        src = params.get("src")
        dest = params.get("dest")
        direction = params.get("direction", "upload")

        if not src or not dest:
            return {
                "success": False,
                "message": "Paramètres 'src' et 'dest' requis",
                "changed": False,
            }

        try:
            if direction == "upload":
                # Copier du local vers le distant
                success = connection.upload_file(src, dest)
                if success:
                    logger.info(f"✅ Fichier {src} copié vers {dest}")
                    return {
                        "success": True,
                        "message": f"Fichier {src} copié vers {dest}",
                        "changed": True,
                    }
                else:
                    logger.error(f"❌ Échec de la copie de {src} vers {dest}")
                    return {
                        "success": False,
                        "message": f"Échec de la copie de {src}",
                        "changed": False,
                    }

            elif direction == "download":
                # Copier du distant vers le local
                success = connection.download_file(src, dest)
                if success:
                    logger.info(f"✅ Fichier {src} copié vers {dest}")
                    return {
                        "success": True,
                        "message": f"Fichier {src} copié vers {dest}",
                        "changed": True,
                    }
                else:
                    logger.error(f"❌ Échec du téléchargement de {src}")
                    return {
                        "success": False,
                        "message": f"Échec du téléchargement de {src}",
                        "changed": False,
                    }

            else:
                return {
                    "success": False,
                    "message": f"Direction invalide: {direction}. Utilisez 'upload' ou 'download'",
                    "changed": False,
                }

        except Exception as e:
            logger.error(f"❌ Erreur lors de la copie: {e}")
            return {
                "success": False,
                "message": str(e),
                "changed": False,
            }

