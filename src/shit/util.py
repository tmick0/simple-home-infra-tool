import subprocess
import logging

def shell_command(args, log_context):
    proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    for line in proc.stdout:
        for l in line.decode('utf8').split("\n"):
            logging.info(f"[{log_context}] {l}")
    proc.wait()
    return proc.returncode
