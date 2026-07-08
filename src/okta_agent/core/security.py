from functools import lru_cache

from cryptography.fernet import Fernet, InvalidToken

from okta_agent.core.config import get_settings
from okta_agent.core.exceptions import ConfigurationError


class SecretCipher:
    """Encrypts/decrypts tenant secrets at rest using Fernet."""

    def __init__(self, key: str) -> None:
        if not key:
            raise ConfigurationError("SECRET_ENCRYPTION_KEY is not configured")
        try:
            self._fernet = Fernet(key.encode("utf-8"))
        except (ValueError, TypeError) as exc:
            raise ConfigurationError("SECRET_ENCRYPTION_KEY is invalid") from exc

    def encrypt(self, plaintext: str) -> str:
        return self._fernet.encrypt(plaintext.encode("utf-8")).decode("utf-8")

    def decrypt(self, ciphertext: str) -> str:
        try:
            return self._fernet.decrypt(ciphertext.encode("utf-8")).decode("utf-8")
        except InvalidToken as exc:
            raise ConfigurationError("Unable to decrypt tenant secret") from exc


@lru_cache
def get_secret_cipher() -> SecretCipher:
    return SecretCipher(get_settings().secret_encryption_key)
