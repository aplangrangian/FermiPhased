import os
import yaml

def prompt(msg, default=None):
    """Prompt for user input to generate setup.yaml with optional default."""
    if default:
        val = input(f"{msg} [{default}]: ").strip()
        return val if val else default
    return input(f"{msg}: ").strip()


def create_setup(config_path):
    """Create configuration ``setup.yaml'' that holds environment variables."""
    print("\n⚙️ No setup.yaml found — creating one...\n")

    config = {
        "ssh": {
            "host": prompt("SSH host (gwu.cluster.edu)"),
            "username": prompt("SSH username (alexlange)"),
            "key_path": os.path.expanduser(prompt("SSH key path (~/.ssh/id_rsa)")),
        },

        "paths": {
            "cluster_fermi_make_dir": prompt("Cluster Fermi dir (./4FGL_Make)"),
            "local_fermi_make_dir": prompt("Local Fermi dir (./4FGL_Make)"),

            "galdiff_local": prompt("Local GALDIFF path (./gll_iem_v07.fits)"),
            "isodiff_local": prompt("Local ISODIFF path (./iso_P8R3_SOURCE_V3_v1.txt)"),

            "galdiff_cluster": prompt("Cluster GALDIFF path (./gll_iem_v07.fits)"),
            "isodiff_cluster": prompt("Cluster ISODIFF path (./iso_P8R3_SOURCE_V3_v1.txt)"),

            "catalog_cluster": prompt("Cluster catalog path (./gll_psc_v35.fit)"),
            "ext_catalog_cluster": prompt("Cluster extended catalog path"),

            "catalog_local": prompt("Local catalog path (./gll_psc_v35.fit)"),
            "ext_catalog_local": prompt("Local extended catalog path (./Extended_12years)"),
        },

        "env": {
            "conda_script": prompt("Conda init script path (/c1/apps/anaconda/2021.05/etc/profile.d/conda.sh)"),
            "environment": prompt("Conda environment name (fermipy)"),
        },

        "email": prompt("Email address (alexlange@gwu.edu)"),
    }

    with open(config_path, "w") as f:
        yaml.dump(config, f, sort_keys=False)

    print(f"\nConfig saved → {config_path}\n")

    return config


def load_config(config_path="setup.yaml"):
    """Load configuration file."""
    config_path = os.path.expanduser(config_path)

    if not os.path.exists(config_path):
        return create_setup(config_path)

    with open(config_path, "r") as f:
        return yaml.safe_load(f)
