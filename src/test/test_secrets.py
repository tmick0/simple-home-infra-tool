import pytest
import yaml
from pathlib import Path
from cryptography.fernet import Fernet

from shit.vault import SecretsVault, SecretsManager
from shit.secrets import SecretsConfigParser, SecretEntry, RootKeyConfig, SecretsConfig

# Helper to generate a secrets config dict and write to file

def create_secrets_yaml(tmp_path, root_key: bytes, host_secret: bytes, secret_name: str, secret_value: str) -> str:
    """Generate a YAML file containing a secrets config with one secret.

    Returns the file path.
    """
    # Encrypt root key with host secret
    encrypted_root_key = SecretsVault.encrypt_root_key(root_key, host_secret)
    # Encrypt secret value with root key
    f = Fernet(root_key)
    encrypted_secret_value = f.encrypt(secret_value.encode()).decode()

    data = {
        "shit-secrets": {
            "root": {
                "host_secret_path": str(tmp_path / "host_secret"),
                "ciphertext": encrypted_root_key,
            },
            "secrets": [
                {
                    "name": secret_name,
                    "ciphertext": encrypted_secret_value,
                }
            ],
        }
    }
    yaml_path = tmp_path / "secrets.yml"
    yaml_path.write_text(yaml.dump(data, sort_keys=False))
    return str(yaml_path)


def test_secrets_config_parser_load_and_save(tmp_path):
    # Generate keys
    root_key = SecretsVault.generate_root_key()
    host_secret = SecretsVault.generate_host_secret()
    secret_name = "api-key"
    secret_value = "super-secret"

    yaml_path = create_secrets_yaml(tmp_path, root_key, host_secret, secret_name, secret_value)

    # Load configuration
    config = SecretsConfigParser.load_file(yaml_path)

    assert isinstance(config, SecretsConfig)
    assert isinstance(config.root, RootKeyConfig)
    assert config.root.host_secret_path == str(tmp_path / "host_secret")

    # Ensure ciphertexts match what we generated
    f = Fernet(host_secret)
    assert f.decrypt(config.root.ciphertext.encode()) == root_key

    assert len(config.secrets) == 1
    entry = config.secrets[0]
    assert isinstance(entry, SecretEntry)
    assert entry.name == secret_name
    # Verify that the secret ciphertext decrypts to the original value
    f = Fernet(root_key)
    assert f.decrypt(entry.ciphertext.encode()).decode() == secret_value

    # Save configuration back to a new file and load again
    new_yaml_path = tmp_path / "secrets_copy.yml"
    SecretsConfigParser.save_file(str(new_yaml_path), config)
    config2 = SecretsConfigParser.load_file(str(new_yaml_path))
    assert config2.root.ciphertext == config.root.ciphertext
    assert len(config2.secrets) == 1
    assert config2.secrets[0].name == secret_name


def test_secrets_manager_operations(tmp_path):
    root_key = SecretsVault.generate_root_key()
    host_secret = SecretsVault.generate_host_secret()
    yaml_path = create_secrets_yaml(tmp_path, root_key, host_secret, "sword", "sharp")
    config = SecretsConfigParser.load_file(yaml_path)

    manager = SecretsManager(Path("dummy"))
    # Manager not loaded yet should raise
    with pytest.raises(ValueError, match="Secrets manager not loaded"):
        manager.get_secret("sword")

    manager.load(config, root_key)
    # Retrieve existing secret
    assert manager.get_secret("sword") == "sharp"

    # Create a new secret
    manager.create_secret("shield", "defense")
    assert manager.get_secret("shield") == "defense"

    # Updating existing secret
    manager.update_secret("sword", "keen")
    assert manager.get_secret("sword") == "keen"

    # Trying to create a duplicate secret should raise
    with pytest.raises(ValueError, match="Secret 'sword' already exists. Use 'update' instead."):
        manager.create_secret("sword", "blunt")

    # Trying to get a non‑existent secret should raise
    with pytest.raises(ValueError, match="Secret 'unknown' not found"):
        manager.get_secret("unknown")


def test_secrets_vault_roundtrip(tmp_path):
    root_key = SecretsVault.generate_root_key()
    host_secret = SecretsVault.generate_host_secret()
    encrypted_root = SecretsVault.encrypt_root_key(root_key, host_secret)
    decrypted = SecretsVault.decrypt_root_key(encrypted_root, host_secret)
    assert decrypted == root_key


def test_secrets_config_parser_errors(tmp_path):
    # Empty file
    empty_file = tmp_path / "empty.yml"
    empty_file.write_text("")
    with pytest.raises(ValueError, match="Secrets file .* is empty"):
        SecretsConfigParser.load_file(str(empty_file))

    # Missing shit-secrets key
    bad_yaml_path = tmp_path / "bad.yml"
    bad_yaml_path.write_text("""{\n  not-shit-secrets: {}\n}\n""")
    with pytest.raises(ValueError, match="Missing 'shit-secrets' key"):
        SecretsConfigParser.load_file(str(bad_yaml_path))

    # Missing root key
    bad_yaml_path2 = tmp_path / "bad2.yml"
    bad_yaml_path2.write_text("""{\n  shit-secrets: {\n    secrets: []\n  }\n}\n""")
    with pytest.raises(ValueError, match="Missing 'root' key in 'shit-secrets'"):
        SecretsConfigParser.load_file(str(bad_yaml_path2))

