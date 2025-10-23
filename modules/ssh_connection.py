"""Module de connexion SSH pour l'orchestrateur."""

import logging
import paramiko
from typing import Optional, Tuple

logger = logging.getLogger(__name__)


class SSHConnection:
    """Gère une connexion SSH vers un serveur distant."""

    def __init__(
        self,
        host: str,
        username: str,
        port: int = 22,
        password: Optional[str] = None,
        key_file: Optional[str] = None,
    ):
        """
        Initialise une connexion SSH.

        Args:
            host: Adresse IP ou nom d'hôte du serveur
            username: Nom d'utilisateur SSH
            port: Port SSH (par défaut 22)
            password: Mot de passe (optionnel)
            key_file: Chemin vers la clé privée SSH (optionnel)
        """
        self.host = host
        self.username = username
        self.port = port
        self.password = password
        self.key_file = key_file
        self.client: Optional[paramiko.SSHClient] = None
        self.sftp: Optional[paramiko.SFTPClient] = None

    def connect(self) -> bool:
        """
        Établit la connexion SSH.

        Returns:
            True si la connexion est réussie, False sinon
        """
        try:
            self.client = paramiko.SSHClient()
            self.client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

            if self.key_file:
                logger.info(
                    f"Connexion à {self.host}:{self.port} avec clé SSH {self.key_file}"
                )
                self.client.connect(
                    hostname=self.host,
                    port=self.port,
                    username=self.username,
                    key_filename=self.key_file,
                )
            else:
                logger.info(f"Connexion à {self.host}:{self.port} avec mot de passe")
                self.client.connect(
                    hostname=self.host,
                    port=self.port,
                    username=self.username,
                    password=self.password,
                )

            # Initialiser SFTP pour les transferts de fichiers
            self.sftp = self.client.open_sftp()
            return True

        except Exception as e:
            logger.error(f"Erreur de connexion SSH à {self.host}: {e}")
            return False

    def execute_command(self, command: str) -> Tuple[int, str, str]:
        """
        Exécute une commande sur le serveur distant.

        Args:
            command: Commande à exécuter

        Returns:
            Tuple (code_retour, stdout, stderr)
        """
        if not self.client:
            raise RuntimeError("Connexion SSH non établie")

        try:
            # Si la commande contient sudo et qu'on a un mot de passe, on utilise -S pour passer le mot de passe via stdin
            if "sudo" in command and self.password:
                stdin, stdout, stderr = self.client.exec_command(command, get_pty=True)
                # Envoyer le mot de passe pour sudo
                stdin.write(self.password + "\n")
                stdin.flush()
            else:
                stdin, stdout, stderr = self.client.exec_command(command)
            
            exit_code = stdout.channel.recv_exit_status()
            stdout_text = stdout.read().decode("utf-8").strip()
            stderr_text = stderr.read().decode("utf-8").strip()

            return exit_code, stdout_text, stderr_text

        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de '{command}': {e}")
            return 1, "", str(e)

    def upload_file(self, local_path: str, remote_path: str) -> bool:
        """
        Upload un fichier local vers le serveur distant.

        Args:
            local_path: Chemin du fichier local
            remote_path: Chemin de destination sur le serveur

        Returns:
            True si le transfert est réussi, False sinon
        """
        if not self.sftp:
            raise RuntimeError("SFTP non initialisé")

        try:
            self.sftp.put(local_path, remote_path)
            logger.debug(f"Fichier {local_path} uploadé vers {remote_path}")
            return True
        except Exception as e:
            logger.error(f"Erreur lors du transfert de {local_path}: {e}")
            return False

    def download_file(self, remote_path: str, local_path: str) -> bool:
        """
        Télécharge un fichier depuis le serveur distant.

        Args:
            remote_path: Chemin du fichier sur le serveur
            local_path: Chemin de destination local

        Returns:
            True si le transfert est réussi, False sinon
        """
        if not self.sftp:
            raise RuntimeError("SFTP non initialisé")

        try:
            self.sftp.get(remote_path, local_path)
            logger.debug(f"Fichier {remote_path} téléchargé vers {local_path}")
            return True
        except Exception as e:
            logger.error(f"Erreur lors du téléchargement de {remote_path}: {e}")
            return False

    def close(self):
        """Ferme la connexion SSH."""
        if self.sftp:
            self.sftp.close()
        if self.client:
            self.client.close()
            logger.debug(f"Connexion SSH fermée pour {self.host}")

    def __enter__(self):
        """Support du context manager."""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Support du context manager."""
        self.close()

