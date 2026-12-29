"""Compatibility launcher for FermiPhased (python FermiPhased.py)."""
import sys

from fermiphased.config import create_setup, load_config, prompt
from fermiphased.gui import FermiScriptGenerator, main
from fermiphased.remote import create_ssh_client, scp_transfer

if __name__ == "__main__":
    sys.exit(main())
