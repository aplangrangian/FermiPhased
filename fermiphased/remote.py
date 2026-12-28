import os
import paramiko
from scp import SCPClient
from tqdm import tqdm

def create_ssh_client(hostname, username, key_filename):
    """Create and return an SSH client connection using key authentication."""
    ssh = paramiko.SSHClient()
    # Accept new host keys automatically
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(hostname, username=username, key_filename=os.path.expanduser(
        key_filename))
    return ssh

def scp_transfer(LOCAL_PATH, REMOTE_PATH,config):
    """Transfers scripts to the remote server with a progress bar."""
    ssh = None
    scp = None
    SSH_HOST = config["ssh"]["host"]
    SSH_USERNAME = config["ssh"]["username"]
    SSH_KEY_PATH = config["ssh"]["key_path"]
    try:
        ssh = create_ssh_client(SSH_HOST, SSH_USERNAME, SSH_KEY_PATH)
        ssh.get_transport().set_keepalive(30)
        scp = SCPClient(ssh.get_transport())
        print("trying...")
        clean_cmd = f'find {REMOTE_PATH} -maxdepth 1 -type f -name "*.sh" -delete'
        ssh.exec_command(clean_cmd)
        print("-------- Old shell scripts deleted --------")
        flag_cmd = f'find {REMOTE_PATH} -maxdepth 1 -type f -name "done*" -delete'
        ssh.exec_command(flag_cmd)
        print("-------- Old flags  deleted --------")
        files_to_transfer = [
            f for f in os.listdir(LOCAL_PATH)
            if f.endswith(".sh") or f.endswith(".yaml") or f == "analyze_phases.py"
        ]

        if not files_to_transfer:
            print("No scripts found to transfer.")
            return

        print(f"Uploading {len(files_to_transfer)} files → {REMOTE_PATH}\n")

        with tqdm(total=len(files_to_transfer), unit="file") as pbar:
            for file in files_to_transfer:
                scp.put(
                    os.path.join(LOCAL_PATH, file),
                    os.path.join(REMOTE_PATH, file),
                )
                pbar.set_postfix_str(f"Uploading: {file}")
                pbar.update(1)
        scp.close()
        print("-------- Upload complete --------")
        mv_cmd = f'cd {REMOTE_PATH}'
        ssh.exec_command(mv_cmd)
        cmd = f'''bash -l -c "
        cd {REMOTE_PATH} || exit 1

        shopt -s nullglob
        for f in phase_batch_*.sh; do
            echo Submitting \$f
            sbatch \"\$f\"
        done
        "'''

        stdin, stdout, stderr = ssh.exec_command(cmd)

        # wait for completion and print output
        stdout.channel.recv_exit_status()
        # print(stdout.read().decode())
        # print(stderr.read().decode())

        print("-------- SBATCHs Submitted --------")
    except Exception as e:
        print(f"SCP Upload Error: {e}")
